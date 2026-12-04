"""Fixed own-workspace DOCX export; isolated local rendering, create-only PDF.

The renderer sees a private input copy, system fonts and the installed, read-only
LibreOffice toolchain. It never receives a user path, shell command or network.
"""
from io import BytesIO
import base64
import binascii
import hashlib
import json
import os
from pathlib import Path
import pwd
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time
from xml.etree import ElementTree as ET
from xml.parsers import expat
from zipfile import ZipFile, BadZipFile
import zlib

MAX_OUTPUT = 1000000
PAGE_EVIDENCE_LIMIT = 4_000_000
RENDER_SECONDS = 40
_TOOLCHAIN_NAME = 'libreoffice-26.2.5.2-ubuntu26.04-amd64'
_PRESENTATION_TOOLCHAIN_NAME = 'libreofficedev-26.2.5.2-frw-b711-c459-direct-20261111'
_PREFIX = '/opt/friday-document-toolchain'


class ExportRefused(ValueError):
    """Finite public codes, without private filenames or child diagnostics."""


def _source_spec(content, cap):
    from hermes_cli.friday_user_scope import ScopeDenied
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result: raise ScopeDenied()
            result[key] = value
        return result
    if not isinstance(content, str) or len(content) > 4096:
        raise ScopeDenied()
    try:
        spec = json.loads(content, object_pairs_hook=pairs)
        if not isinstance(spec, dict) or set(spec) != {'source'}: raise ScopeDenied()
        raw = spec['source']
        if not isinstance(raw, str) or not raw or '\x00' in raw: raise ScopeDenied()
        source = Path(raw)
        root = cap.home/'workspace'
        if not source.is_absolute(): source = root/source
        relative = source.relative_to(root)
        if (not relative.parts or source.suffix.lower() != '.docx'
                or any(p in ('.', '..') or p.startswith('.') for p in relative.parts)):
            raise ScopeDenied()
        return source, relative.as_posix()
    except (ValueError, TypeError, KeyError, RecursionError):
        raise ScopeDenied() from None


def _footer_template(footer, w):
    """Return a flat mixture of footer literals and decimal page fields."""
    children = list(footer)
    if len(children) != 1 or children[0].tag != w+'p':
        raise ExportRefused('unsupported_package')
    runs = list(children[0])
    if runs and runs[0].tag == w+'pPr':
        runs.pop(0)
    if not 1 <= len(runs) <= 32:
        raise ExportRefused('unsupported_package')
    items = []
    for run in runs:
        nodes = list(run)
        if nodes and nodes[0].tag == w+'rPr':
            nodes.pop(0)
        if run.tag != w+'r' or len(nodes) != 1 or len(nodes[0]):
            raise ExportRefused('unsupported_package')
        items.append(nodes[0])
    template, fields = [], set()
    i = 0
    while i < len(items):
        item = items[i]
        if item.tag == w+'t':
            text = item.text or ''
            if len(text) > 256 or any(ord(c) < 32 for c in text):
                raise ExportRefused('unsupported_package')
            template.append(('literal', text))
            i += 1
            continue
        group = items[i:i+5]
        if [node.tag for node in group] != [w+'fldChar',w+'instrText',w+'fldChar',w+'t',w+'fldChar']:
            raise ExportRefused('unsupported_package')
        for node, label in zip((group[0], group[2], group[4]), ('begin','separate','end')):
            allowed = {w+'fldCharType', w+'dirty'} if label == 'begin' else {w+'fldCharType'}
            if (set(node.attrib) - allowed or node.get(w+'fldCharType') != label or node.text
                    or node.get(w+'dirty', 'true') not in ('true','false','1','0')):
                raise ExportRefused('unsupported_package')
        instr = group[1]
        if set(instr.attrib) - {'{http://www.w3.org/XML/1998/namespace}space'}:
            raise ExportRefused('unsupported_package')
        field = (instr.text or '').strip(' ')
        if field not in ('PAGE','NUMPAGES') or field in fields:
            raise ExportRefused('unsupported_package')
        fields.add(field)
        template.append((field, ''))
        i += 5
    if 'PAGE' not in fields:
        raise ExportRefused('unsupported_package')
    return template


def _page_footer(data, w, field_tags):
    from tools.scoped_word_profiles import _Package, R, WordProfileError

    try:
        package = _Package(data, 'docx')
    except WordProfileError:
        raise ExportRefused('unsupported_package') from None
    if package.active or package.macro:
        raise ExportRefused('unsupported_package')
    if any(kind.lower().endswith(('xml','+xml')) and name not in package.xml
           for name, kind in package.types.items()):
        raise ExportRefused('unsupported_package')
    document = package.xml['word/document.xml']
    sections = list(document.iter(w+'sectPr'))
    if len(sections) != 1 or not len(package.body) or sections[0] is not package.body[-1]:
        raise ExportRefused('unsupported_package')
    section = sections[0]
    if any(next(section.iter(w+tag), None) is not None for tag in ('pgNumType','titlePg')):
        raise ExportRefused('unsupported_package')
    rels = package.relationships.get('word/document.xml', {})
    settings_type = 'application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml'
    settings_parts = [name for kind, name in rels.values() if kind == R+'/settings']
    if (len(settings_parts) > 1 or
            set(settings_parts) != {name for name, kind in package.types.items() if kind == settings_type}):
        raise ExportRefused('unsupported_package')
    if settings_parts:
        settings = package.xml.get(settings_parts[0])
        if settings is None or settings.tag != w+'settings' or next(settings.iter(w+'evenAndOddHeaders'), None) is not None:
            raise ExportRefused('unsupported_package')
    refs = section.findall(w+'footerReference')
    rel_id = '{'+R+'}id'
    if (len(refs) != 1 or list(document.iter(w+'footerReference')) != refs
            or len(refs[0]) or set(refs[0].attrib) != {w+'type', rel_id}
            or refs[0].get(w+'type') != 'default'):
        raise ExportRefused('unsupported_package')
    relation = rels.get(refs[0].get(rel_id))
    if relation is None or relation[0] != R+'/footer':
        raise ExportRefused('unsupported_package')
    part = relation[1]
    footer = package.xml.get(part)
    if (footer is None or footer.tag != w+'ftr' or
            package.types[part] != 'application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml'):
        raise ExportRefused('unsupported_package')
    if any(node.tag in field_tags for name, root in package.xml.items()
           if name != part for node in root.iter()):
        raise ExportRefused('unsupported_package')
    template = _footer_template(footer, w)
    field_count = sum(kind != 'literal' for kind, _ in template)
    if sum(node.tag in field_tags for node in footer.iter()) != 4 * field_count:
        raise ExportRefused('unsupported_package')
    def folded_text(text):
        return ''.join(text.split()).casefold()

    anchors = sorted(
        (folded_text(text) for kind, text in template
         if kind == 'literal' and sum(char.isalpha() for char in text) >= 3),
        key=len, reverse=True)
    if not anchors:
        raise ExportRefused('unsupported_package')
    anchor = anchors[0]
    if any(anchor in folded_text(''.join(t.text or '' for t in p.iter(w+'t')))
           for name, root in package.xml.items() if name != part for p in root.iter(w+'p')):
        raise ExportRefused('unsupported_package')
    return template


def _validate_docx(data):
    from hermes_cli.friday_workspace_docx import _edit_parts, _EditRefused, _edit_xml, _W
    field_tags = {_W+tag for tag in ('instrText','delInstrText','fldChar','fldSimple')}
    found_fields = False
    try:
        with ZipFile(BytesIO(data)) as package:
            _, parts = _edit_parts(package)
        for name, raw in parts.items():
            if name.startswith(('word/embeddings/', 'word/activeX/')):
                raise ExportRefused('unsupported_package')
            if name.lower().endswith('.xml'):
                root, _ = _edit_xml(raw)
                for n in root.iter():
                    if n.tag in {_W+'altChunk', _W+'object', _W+'control'}:
                        raise ExportRefused('unsupported_package')
                    if n.tag in field_tags:
                        found_fields = True
    except (BadZipFile, KeyError, _EditRefused, RuntimeError, ET.ParseError,
            expat.ExpatError, zlib.error, NotImplementedError, OSError):
        raise ExportRefused('unsupported_package') from None
    return _page_footer(data, _W, field_tags) if found_fields else None


def _toolchain(*, family='default'):
    if type(family) is not str or family not in ('default', 'presentation'):
        raise ExportRefused('renderer_unavailable')
    name = _TOOLCHAIN_NAME if family == 'default' else _PRESENTATION_TOOLCHAIN_NAME
    root = Path(pwd.getpwuid(os.getuid()).pw_dir)/'.jericho/toolchains'/name
    try:
        info = root.lstat()
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid()
                or info.st_mode & 0o277 or root.resolve() != root):
            raise ExportRefused('renderer_unavailable')
        if not (root/'root/usr/lib/libreoffice/program/soffice').is_file():
            raise ExportRefused('renderer_unavailable')
        if not (root/'share-merged').is_dir(): raise ExportRefused('renderer_unavailable')
    except OSError:
        raise ExportRefused('renderer_unavailable') from None
    return root


def _argv(work, toolchain):
    argv = ['/usr/bin/bwrap', '--unshare-all', '--die-with-parent', '--new-session',
            '--as-pid-1', '--cap-drop', 'ALL', '--clearenv', '--ro-bind', '/usr', '/usr']
    for alias in ('bin', 'sbin', 'lib', 'lib64'):
        path = Path('/')/alias
        if path.exists():
            target = path.resolve()
            if not target.is_relative_to('/usr'): raise ExportRefused('renderer_unavailable')
            argv += ['--symlink', str(target), str(path)]
    argv += ['--proc', '/proc', '--dev', '/dev', '--tmpfs', '/tmp', '--dir', '/opt',
             '--ro-bind', str(toolchain), _PREFIX,
             '--ro-bind', '/usr/share', _PREFIX+'/.host-share',
             '--ro-bind', str(toolchain/'share-merged'), '/usr/share', '--dir', '/etc']
    for path in ('/etc/fonts', '/etc/ld.so.cache', '/var/cache/fontconfig'):
        if Path(path).exists(): argv += ['--ro-bind', path, path]
    argv += ['--bind', str(work), '/work', '--ro-bind', str(work/'input.docx'), '/work/input.docx',
             '--ro-bind', str(work/'renderer.py'), '/renderer.py', '--chdir', '/work',
             '--remount-ro', '/', '--', '/usr/bin/python3', '-I', '-B', '-S',
             '/renderer.py', '--render']
    return argv


class _RenderCustody:
    """Finite child registered in the existing native turn's synchronous stop fence."""
    uses_web = False

    def __init__(self, call):
        self.call, self.process = call, None
        self.lock = threading.RLock()

    def stop(self):
        with self.lock:
            process = self.process
            if process is not None:
                try:
                    # Own new process group; namespace init death reaps all children.
                    if process.poll() is None:
                        try: os.killpg(process.pid, signal.SIGKILL)
                        except ProcessLookupError: pass
                    process.wait(timeout=2)
                except (OSError, subprocess.TimeoutExpired):
                    return {'status': 'STOP_UNCONFIRMED', 'reason': 'document_renderer_unsettled'}
            return {'status': 'QUIESCENT'}


class _RenderRegistry:
    """Adapt local custody to the existing original-call stop interface."""

    def __init__(self, custody):
        self.custody = custody

    def settle_web(self, session, *, stop):
        if session is not self.custody or stop is not True:
            return {'status': 'STOP_UNCONFIRMED', 'reason': 'document_custody_mismatch'}
        return self.custody.stop()


def _run(cap, argv, work):
    from agent.web_call_context import _current, same_web_authority
    from hermes_cli.friday_workspace_revision import check
    call = _current.get()
    if call is None or not same_web_authority(call): raise ExportRefused('native_deadline_required')
    custody = _RenderCustody(call)
    registry = _RenderRegistry(custody)
    bound = False
    prior = None
    deadline = min(call.deadline(), time.monotonic()+RENDER_SECONDS)
    try:
        with call.turn.lock:
            check(cap)
            if call.session is not None or call.registry is not None:
                raise ExportRefused('native_custody_busy')
            if time.monotonic() >= deadline: raise TimeoutError()
            prior = call.session, call.registry
            call.session, call.registry = custody, registry
            bound = True
            call.turn.calls.add(custody)
            # Original-call stop, turn stop and launch share the native stop lock.
            custody.process = subprocess.Popen(argv, cwd=work, stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True,
                start_new_session=True, env={'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8'})
        while custody.process.poll() is None:
            check(cap)
            if time.monotonic() >= deadline: raise TimeoutError()
            try: custody.process.wait(timeout=min(.05, max(.001, deadline-time.monotonic())))
            except subprocess.TimeoutExpired: pass
        check(cap)
        if custody.process.returncode != 0: raise ExportRefused('renderer_failed')
    finally:
        receipt = custody.stop()
        with call.turn.lock:
            if receipt['status'] == 'QUIESCENT':
                if bound and (call.session is not custody or call.registry is not registry):
                    receipt = {'status': 'STOP_UNCONFIRMED', 'reason': 'document_custody_mismatch'}
                else:
                    if bound:
                        call.session, call.registry = prior
                    call.turn.calls.discard(custody)
        if receipt['status'] != 'QUIESCENT':
            if hasattr(call, 'agent'): call.agent._friday_reply_effect_unknown = True
            raise ExportRefused('renderer_cleanup_unconfirmed')


def _private_bytes(parent, leaf, limit, *, noatime=False):
    flags = os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK
    if noatime:
        flags |= os.O_NOATIME
    item = os.open(leaf, flags, dir_fd=parent)
    try:
        before = os.fstat(item)
        if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_mode & 0o077
                or before.st_uid != os.getuid() or not 0 < before.st_size <= limit):
            raise ExportRefused('invalid_pdf')
        chunks, size = [], 0
        while chunk := os.read(item, min(65536, limit+1-size)):
            chunks.append(chunk); size += len(chunk)
            if size > limit: raise ExportRefused('invalid_pdf')
        after = os.fstat(item)
        named = os.stat(leaf, dir_fd=parent, follow_symlinks=False)
        fields = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
        identity = lambda st: tuple(getattr(st, f) for f in fields)
        if (identity(before) != identity(after) or identity(after) != identity(named)
                or size != before.st_size): raise ExportRefused('invalid_pdf')
        return b''.join(chunks)
    finally:
        os.close(item)


def _read_pdf(work):
    root = output = None
    try:
        root = os.open(work, os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        output = os.open('out', os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW, dir_fd=root)
        for descriptor in (root, output):
            info = os.fstat(descriptor)
            if info.st_uid != os.getuid() or info.st_mode & 0o077:
                raise ExportRefused('invalid_pdf')
        data = _private_bytes(output, 'input.pdf', MAX_OUTPUT)
        if not data.startswith(b'%PDF-') or not data.rstrip().endswith(b'%%EOF'):
            raise ExportRefused('invalid_pdf')
        # All child processes are reaped; both reads still distrust scratch paths.
        if _private_bytes(root, 'validated', 14) != b'PDF_VALIDATED\n':
            raise ExportRefused('invalid_pdf')
        return data
    except OSError:
        raise ExportRefused('invalid_pdf') from None
    finally:
        if output is not None: os.close(output)
        if root is not None: os.close(root)


def _verify_page_footer(cap, work, template, pdf):
    from hermes_cli.friday_workspace_revision import check
    from tools.scoped_document_pdf import bbox_pages, DocumentPDFError

    root = os.open(work, os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        info = _private_bytes(root, 'pdfinfo', 8192)
        bbox = _private_bytes(root, 'footer-bbox.xhtml', PAGE_EVIDENCE_LIMIT)
        proof = _private_bytes(root, 'footer-pdf.sha256', 64)
        if proof != hashlib.sha256(pdf).hexdigest().encode('ascii'):
            raise ExportRefused('page_fields_unverified')
        pages, geometry = bbox_pages(bbox, checkpoint=lambda: check(cap), with_geometry=True)
        total = _check_pdf_info(info)
        if total != len(pages):
            raise ExportRefused('page_fields_unverified')
        for index, (words, (_, height)) in enumerate(zip(pages, geometry), 1):
            values = {'PAGE': str(index), 'NUMPAGES': str(total)}
            expected = ''.join(text if kind == 'literal' else values[kind] for kind,text in template)
            last = [word for word in words if word['line'] == words[-1]['line']]
            if (any(word['bounds'][1] < height * .75 for word in last) or
                    ' '.join(word['text'] for word in last) != ' '.join(expected.split())):
                raise ExportRefused('page_fields_unverified')
        return total
    except (DocumentPDFError, OSError, ValueError):
        raise ExportRefused('page_fields_unverified') from None
    finally:
        os.close(root)


_TOC_BANK_PINS = {
    'toolchain-manifest.json': 'be0ae2aff41e34bb21d29713a1250f693b23720f730d31678d924b335b36b3b7',
    'root/usr/lib/libreoffice/program/soffice': '3d585422d7cdddf9bcc954e7064da24c7e44d43508a5abaeb11de9d918d24f13',
    'root/usr/lib/libreoffice/program/soffice.bin': 'd45b782714fd82ee901f577241abe1d023884c97843d8e019d30396cb9979518',
    'root/usr/lib/libreoffice/program/oosplash': 'da37e8d61b107c86671d66f4af9edfb840faf5d8f17536bbf5758b86bed6feeb',
    'root/usr/lib/libreoffice/share/registry/writer.xcd': '0da417eec136ffaf9c8139b2300df940f28a9d026ce95c4c9c8f198439d5d337',
}


def _toc_bridge(toolchain):
    """Read only the fixed verified stock bridge into private staging bytes."""
    from hermes_cli import friday_workspace_pdf_toc_child as child

    directory = Path(__file__).resolve().parent / 'data'
    prefix = 'friday_writer_toc_'
    asset_paths = {name: prefix + name + '.b64' for name in child.BRIDGE_PINS}
    root = None
    try:
        for relative, pin in _TOC_BANK_PINS.items():
            path = toolchain / relative
            if path.resolve(strict=True) != path:
                raise ExportRefused('toc_bridge_unavailable')
            fd = os.open(path.parent, os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
            try:
                data = _private_bytes(fd, path.name, MAX_OUTPUT, noatime=True)
            finally:
                os.close(fd)
            if hashlib.sha256(data).hexdigest() != pin:
                raise ExportRefused('toc_bridge_unavailable')
        root = os.open(directory, os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        owner = os.fstat(root)
        if (owner.st_uid != os.getuid() or owner.st_mode & 0o077 or
                {name for name in os.listdir(root) if name.startswith(prefix)} != set(asset_paths.values())):
            raise ExportRefused('toc_bridge_unavailable')
        files = {}
        for name, pin in child.BRIDGE_PINS.items():
            encoded = _private_bytes(root, asset_paths[name], MAX_OUTPUT, noatime=True)
            raw = base64.b64decode(encoded.replace(b'\n', b''), validate=True)
            if base64.encodebytes(raw) != encoded or hashlib.sha256(raw).hexdigest() != pin:
                raise ExportRefused('toc_bridge_unavailable')
            files[name] = raw
        return files
    except (binascii.Error, ExportRefused, OSError):
        raise ExportRefused('toc_bridge_unavailable') from None
    finally:
        if root is not None: os.close(root)


def _toc_argv(work, toolchain, data, bridge):
    from hermes_cli import friday_workspace_pdf_toc_child as child

    (work/'bridge').mkdir(mode=0o700)
    for name, raw in bridge.items():
        part = work/'bridge'/name
        part.write_bytes(raw)
        part.chmod(0o600)
    child_code = work/'toc-child.py'
    child_code.write_bytes(Path(child.__file__).read_bytes())
    child_code.chmod(0o600)
    setup = work/'toc-setup.json'
    setup.write_text(json.dumps({
        'host_ns': {name: os.readlink(f'/proc/self/ns/{name}') for name in ('net', 'mnt', 'pid')},
        'source_sha256': hashlib.sha256(data).hexdigest(),
    }), encoding='utf-8')
    setup.chmod(0o600)
    argv = _argv(work, toolchain)
    pos = argv.index('--remount-ro')
    argv[pos:pos] = [
        '--ro-bind', str(work/'bridge'), '/bridge',
        '--ro-bind', str(child_code), '/toc-child.py',
        '--ro-bind', str(setup), '/toc-setup.json',
        '--setenv', 'URE_BOOTSTRAP', child.URE,
        '--setenv', 'LD_LIBRARY_PATH', child.LD,
    ]
    argv[-1] = '--render-toc'
    return argv


def _child_bridge_unavailable(work):
    root = os.open(work, os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        return _private_bytes(root, 'toc-bridge-unavailable', 1) == b'1'
    except (ExportRefused, OSError):
        return False
    finally:
        os.close(root)


def _verify_toc_pdf(cap, work, toc, pdf):
    from hermes_cli.friday_workspace_revision import check
    from hermes_cli.friday_workspace_pdf_toc_verify import verify_toc, TocVerificationError
    from tools.scoped_document_pdf import bbox_pages, DocumentPDFError

    root = os.open(work, os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        proof = json.loads(_private_bytes(root, 'toc-index.json', 8192))
        if (type(proof) is not dict or set(proof) != {'pdf_sha256', 'rows'}
                or proof['pdf_sha256'] != hashlib.sha256(pdf).hexdigest()):
            raise ExportRefused('toc_unverified')
        data = _private_bytes(root, 'footer-bbox.xhtml', PAGE_EVIDENCE_LIMIT)
        pages, geometry = bbox_pages(data, checkpoint=lambda: check(cap), with_geometry=True)
        return verify_toc(pages, geometry, toc.headings, proof['rows'])
    except (TocVerificationError, DocumentPDFError, OSError, ValueError, RecursionError):
        raise ExportRefused('toc_unverified') from None
    finally:
        os.close(root)


def render(cap, data, *, footer=None, toc=None):
    from hermes_cli.friday_workspace_revision import check
    check(cap)
    toolchain = _toolchain()
    bridge = _toc_bridge(toolchain) if toc is not None else None
    work = Path(tempfile.mkdtemp(prefix='friday-docx-pdf-'))
    try:
        work.chmod(0o700)
        for name in ('out', 'home', 'tmp'): (work/name).mkdir(mode=0o700)
        (work/'input.docx').write_bytes(data); (work/'input.docx').chmod(0o600)
        (work/'renderer.py').write_bytes(Path(__file__).read_bytes())
        (work/'renderer.py').chmod(0o600)
        if footer is not None:
            (work/'page-footer').touch(mode=0o600, exist_ok=False)
        argv = _argv(work, toolchain) if bridge is None else _toc_argv(work, toolchain, data, bridge)
        try:
            _run(cap, argv, work)
        except ExportRefused as error:
            if toc is not None and str(error) == 'renderer_failed' and _child_bridge_unavailable(work):
                raise ExportRefused('toc_bridge_unavailable') from None
            raise
        result = _read_pdf(work)
        if toc is not None:
            return result, _verify_page_footer(cap, work, footer, result), _verify_toc_pdf(cap, work, toc, result)
        if footer is not None:
            result = result, _verify_page_footer(cap, work, footer, result)
        check(cap)
        return result
    finally:
        try: shutil.rmtree(work)
        except OSError:
            from agent.web_call_context import _current
            call = _current.get()
            if call is not None and hasattr(call, 'agent'):
                call.agent._friday_reply_effect_unknown = True
            raise ExportRefused('renderer_cleanup_unconfirmed') from None


def create_pdf(cap, fd, leaf, path, content):
    from hermes_cli.friday_user_scope import workspace_document, ScopeDenied
    from hermes_cli.friday_workspace_revision import check
    from hermes_cli.friday_workspace_docx import _create_bytes, _check_parent
    check(cap); _check_parent(cap, fd, path)
    source, relative = _source_spec(content, cap)
    try:
        os.stat(leaf, dir_fd=fd, follow_symlinks=False)
        return json.dumps({'success': False, 'error': 'document_already_exists', 'path': path})
    except FileNotFoundError: pass
    try:
        data, _, identity = workspace_document(str(source), with_identity=True)
        toc = None
        verified_toc = None
        try:
            footer = _validate_docx(data)
        except ExportRefused:
            from tools.scoped_word_pdf_toc import profile
            from tools.scoped_word_profiles import WordProfileError
            try:
                toc = profile(data, checkpoint=lambda: check(cap))
            except WordProfileError:
                raise ExportRefused('unsupported_package') from None
            footer = _footer_template(toc.footer, '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}')
        if toc is not None:
            rendered, verified_pages, verified_toc = render(cap, data, footer=footer, toc=toc)
        elif footer is None:
            rendered = render(cap, data)
            verified_pages = None
        else:
            rendered, verified_pages = render(cap, data, footer=footer)
        def verify():
            check(cap)
            current, _, version = workspace_document(str(source), with_identity=True)
            if current != data or version != identity: raise ScopeDenied()
        result = json.loads(_create_bytes(cap, fd, leaf, path, rendered,
                                         output_format='pdf', verify_source=verify))
        if result.get('success'):
            result.update(source=relative, source_sha256=hashlib.sha256(data).hexdigest(),
                          export_mode='docx_pdf', source_unchanged=True)
            if verified_pages is not None:
                result['searchable_footer_page_numbers_verified'] = verified_pages
            if verified_toc is not None:
                result['searchable_toc_entries_verified'] = verified_toc
        return json.dumps(result)
    except ExportRefused as error:
        unknown = str(error) == 'renderer_cleanup_unconfirmed'
        return json.dumps({'success': False, 'error': 'document_export_refused', 'reason': str(error),
                           'effect_disposition': 'unknown' if unknown else 'none'})
    except (TimeoutError, RuntimeError, OSError):
        return json.dumps({'success': False, 'error': 'document_export_stopped', 'effect_disposition': 'none'})


def _check_pdf_info(info):
    # Metadata can contain newlines. Never trust an injected first Pages line.
    pages = re.findall(rb'^Pages:\s+([1-9][0-9]*)\s*$', info, re.MULTILINE)
    if len(info) > 8192 or len(pages) != 1 or int(pages[0]) > 200:
        raise ValueError('invalid_pdf')
    return int(pages[0])


def _render_child(*, toc=False):
    """Stdlib-only fixed namespace entrypoint; no caller-supplied options."""
    import resource
    os.umask(0o077)
    cpus = sorted(os.sched_getaffinity(0))[:2]
    os.sched_setaffinity(0, cpus)
    for key, value in ((resource.RLIMIT_AS, 2*1024**3), (resource.RLIMIT_CPU, 35),
                       (resource.RLIMIT_FSIZE, 16*1024**2), (resource.RLIMIT_CORE, 0),
                       (resource.RLIMIT_NOFILE, 128)):
        resource.setrlimit(key, (value, value))
    program = _PREFIX+'/root/usr/lib/libreoffice/program'
    env = {'PATH': '/usr/bin:/bin', 'HOME': '/work/home', 'TMPDIR': '/work/tmp',
           'LANG': 'C.UTF-8', 'LC_ALL': 'C.UTF-8', 'SAL_USE_VCLPLUGIN': 'svp',
           'XDG_CACHE_HOME': '/work/home/cache', 'XDG_CONFIG_HOME': '/work/home/config',
           'XDG_RUNTIME_DIR': '/work/tmp',
           'LD_LIBRARY_PATH': program+':'+_PREFIX+'/root/usr/lib/x86_64-linux-gnu'}
    if toc:
        import runpy
        setup = json.loads(Path('/toc-setup.json').read_text(encoding='utf-8'))
        if set(setup) != {'host_ns', 'source_sha256'} or not Path('/work/page-footer').is_file():
            raise ValueError('toc_bridge_unavailable')
        child = runpy.run_path('/toc-child.py')
        try:
            child['main'](setup['host_ns'], setup['source_sha256'])
        except child['BridgeUnavailable']:
            with Path('/work/toc-bridge-unavailable').open('xb') as status:
                status.write(b'1')
            raise
    else:
        command = [program+'/soffice', '--headless', '--norestore', '--nodefault',
                   '--nolockcheck', '--nofirststartwizard',
                   '-env:UserInstallation=file:///work/home/profile', '--convert-to',
                   'pdf:writer_pdf_Export', '--outdir', '/work/out', '/work/input.docx']
        subprocess.run(command, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=35, check=True)
    verify_footer = Path('/work/page-footer').exists()
    if verify_footer:
        with open('/work/out/input.pdf', 'rb') as source:
            rendered = source.read(MAX_OUTPUT+1)
        if len(rendered) > MAX_OUTPUT:
            raise ValueError('invalid_pdf')
        pin = hashlib.sha256(rendered).hexdigest().encode('ascii')
    with open('/work/pdfinfo', 'wb') as output:
        subprocess.run(['/usr/bin/pdfinfo', '/work/out/input.pdf'], env=env,
                       stdin=subprocess.DEVNULL, stdout=output,
                       stderr=subprocess.DEVNULL, timeout=3, check=True)
    with open('/work/pdfinfo', 'rb') as output: info = output.read(8193)
    _check_pdf_info(info)
    if verify_footer:
        with open('/work/footer-bbox.xhtml', 'xb') as output:
            subprocess.run(['/usr/bin/pdftotext', '-enc', 'UTF-8', '-bbox-layout', '-cropbox',
                            '/work/out/input.pdf', '-'], env=env, stdin=subprocess.DEVNULL,
                           stdout=output, stderr=subprocess.DEVNULL, timeout=3, check=True)
        with open('/work/out/input.pdf', 'rb') as source:
            if hashlib.sha256(source.read(MAX_OUTPUT+1)).hexdigest().encode('ascii') != pin:
                raise ValueError('invalid_pdf')
        Path('/work/footer-pdf.sha256').write_bytes(pin)
    Path('/work/validated').write_bytes(b'PDF_VALIDATED\n')


if __name__ == '__main__':
    if sys.argv[1:] not in (['--render'], ['--render-toc']): raise SystemExit(2)
    try: _render_child(toc=sys.argv[1]=='--render-toc')
    except BaseException: raise SystemExit(1)
