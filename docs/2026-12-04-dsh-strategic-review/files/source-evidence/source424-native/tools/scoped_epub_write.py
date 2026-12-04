"""Bounded native EPUB3 creation and preserving new-copy paragraph edits."""
from __future__ import annotations

import copy
from datetime import datetime
import io
import json
import posixpath
import re
import struct
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET
from xml.parsers import expat
from xml.sax.saxutils import escape
import zipfile
import zlib

from tools.scoped_epub import (
    CONTAINER, DC, MAX_EXPANDED, MAX_INPUT, MAX_MEMBERS, MAX_PART, OPF, XHTML,
    EPUBError, archive, document_text, extract_epub, fail, local_path, read_member, xml,
)

MAX_JSON = 100_000
MAX_CHAPTERS = 64
MAX_PARAGRAPHS = 512
MAX_FIELD = 4096
MAX_PARAGRAPH = 32_768
EPUB_OPS = 'http://www.idpf.org/2007/ops'
XML_LANG = '{http://www.w3.org/XML/1998/namespace}lang'
GUIDANCE = ('EPUB: read_file returns bounded logical XHTML spine text with explicit omissions; no visual/layout evaluation. '
    'epub_create creates a NEW .epub from exact JSON {"title":"Book","identifier":"urn:uuid:...","language":"en",'
    '"modified":"2026-11-01T00:00:00Z","chapters":[{"heading":"One","paragraphs":["Text"]}],"author":"Optional"}. '
    'author is optional; every other key is required. modified uses whole UTC seconds, YYYY-MM-DDThh:mm:ssZ. Language uses a two/three-letter primary BCP47 syntax profile. Chapters contain exactly heading/paragraphs. '
    'epub_edit creates a NEW .epub from exact JSON {"source":"book.epub","source_sha256":"<current read_file hash>",'
    '"chapter":1,"resource":"OEBPS/chapter-001.xhtml","paragraph":1,"old_text":"Old","new_text":"New",'
    '"modified":"2026-11-01T00:00:01Z"}. Chapter and paragraph are one-based; resource must exactly match that spine item. '
    'Only one plain paragraph and the explicit dcterms:modified value change. Unselected uncompressed member bytes and ZIP entry metadata are preserved; '
    'compressed streams and raw ZIP bytes are not promised unchanged. Rich/ambiguous/active/remote/encrypted/signed inputs refuse. '
    'Both operations use literal Unicode text, not HTML/XML; existing outputs and same-name edits refuse. No renderer, external resource, JavaScript or broad EPUB conformance claim. ')


def _tick(checkpoint):
    if checkpoint is not None:
        checkpoint()


def _text(value, limit=MAX_FIELD, nonempty=True):
    if type(value) is not str or len(value) > limit:
        fail('epub_text_limit_or_type')
    if nonempty and not value.strip():
        fail('epub_text_empty')
    if any(not (ord(c) in (9, 10, 13) or 0x20 <= ord(c) <= 0xd7ff or
                0xe000 <= ord(c) <= 0xfffd or 0x10000 <= ord(c) <= 0x10ffff) for c in value):
        fail('epub_xml_character')
    if len(value.encode('utf-8')) > limit:
        fail('epub_text_limit_or_type')
    return value


def _xml_text(value):
    return escape(value).replace('\r', '&#13;')


def _object(content):
    if type(content) is not str or len(content) > MAX_JSON:
        fail('epub_json_limit_or_type')
    try:
        if len(content.encode('utf-8')) > MAX_JSON:
            fail('epub_json_limit_or_type')
    except UnicodeError:
        fail('epub_json_invalid')
    def pairs(rows):
        result = {}
        for key, value in rows:
            if key in result:
                fail('epub_duplicate_json_key')
            result[key] = value
        return result
    try:
        result = json.loads(content, object_pairs_hook=pairs)
    except EPUBError:
        raise
    except (ValueError, RecursionError):
        fail('epub_json_invalid')
    if type(result) is not dict:
        fail('epub_json_object_required')
    return result


def _modified(value):
    _text(value, 40)
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z', value):
        fail('epub_modified_invalid')
    try:
        datetime.fromisoformat(value[:-1] + '+00:00')
    except ValueError:
        fail('epub_modified_invalid')
    return value


def _identifier(value):
    _text(value, 256)
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9+.-]*:[^\s]+', value):
        fail('epub_identifier_invalid')
    try:
        parsed = urlsplit(value)
    except ValueError:
        fail('epub_identifier_invalid')
    if not parsed.scheme or not parsed.netloc and not parsed.path:
        fail('epub_identifier_invalid')
    return value


def _language(value):
    _text(value, 64)
    # Bounded RFC 5646 language-tag syntax: retain the two/three-letter
    # primary-language profile, with script, region, variants and extensions.
    # Registry validity/grandfathered tags are outside this writer's profile.
    pattern = (r'[a-z]{2,3}(?:-[a-z]{3}){0,3}(?:-[a-z]{4})?'
               r'(?:-(?:[a-z]{2}|[0-9]{3}))?'
               r'(?:-(?:[a-z0-9]{5,8}|[0-9][a-z0-9]{3}))*'
               r'(?:-[0-9a-wy-z](?:-[a-z0-9]{2,8})+)*'
               r'(?:-x(?:-[a-z0-9]{1,8})+)?')
    lower = value.lower()
    if not re.fullmatch(pattern, lower):
        fail('epub_language_invalid')
    tokens = lower.split('-')[1:]
    variants = set()
    singletons = set()
    for token in tokens:
        if token == 'x':
            break
        if len(token) == 1:
            if token in singletons:
                fail('epub_language_invalid')
            singletons.add(token)
        elif not singletons and (len(token) >= 5 or len(token) == 4 and token[0].isdigit()):
            if token in variants:
                fail('epub_language_invalid')
            variants.add(token)
    return value


def _zip_info(name, stored=False):
    row = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
    row.compress_type = zipfile.ZIP_STORED if stored else zipfile.ZIP_DEFLATED
    row.create_system = 3
    row.external_attr = 0o100600 << 16
    return row


def _pack(rows, *, comment=b''):
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w') as target:
        target.comment = comment
        for info, payload in rows:
            target.writestr(info, payload)
    data = output.getvalue()
    if len(data) > MAX_INPUT:
        fail('epub_output_limit')
    return data


def _document(language, heading, paragraphs):
    body = '<h1>' + _xml_text(heading) + '</h1>' + ''.join(
        '<p>' + _xml_text(value) + '</p>' for value in paragraphs)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<html xmlns="' + XHTML + '" lang="' +
        language + '" xml:lang="' + language + '"><head><title>' + _xml_text(heading) +
        '</title></head><body>' + body + '</body></html>').encode('utf-8')


def create_epub(content, *, checkpoint=None):
    spec = _object(content)
    required = {'title', 'identifier', 'language', 'modified', 'chapters'}
    if set(spec) - required - {'author'} or not required <= set(spec):
        fail('epub_create_schema')
    title = _text(spec['title'])
    identifier = _identifier(spec['identifier'])
    language = _language(spec['language'])
    modified = _modified(spec['modified'])
    author = _text(spec['author']) if 'author' in spec else None
    chapters = spec['chapters']
    if type(chapters) is not list or not 1 <= len(chapters) <= MAX_CHAPTERS:
        fail('epub_chapter_limit')
    count = 0
    clean = []
    for chapter in chapters:
        _tick(checkpoint)
        if type(chapter) is not dict or set(chapter) != {'heading', 'paragraphs'}:
            fail('epub_chapter_schema')
        heading = _text(chapter['heading'])
        paragraphs = chapter['paragraphs']
        if type(paragraphs) is not list or not 1 <= len(paragraphs) <= MAX_PARAGRAPHS:
            fail('epub_paragraph_limit')
        count += len(paragraphs)
        if count > MAX_PARAGRAPHS:
            fail('epub_paragraph_limit')
        clean.append((heading, [_text(value, MAX_PARAGRAPH) for value in paragraphs]))
    container = ('<?xml version="1.0" encoding="UTF-8"?>\n<container version="1.0" xmlns="' + CONTAINER +
        '"><rootfiles><rootfile full-path="OEBPS/package.opf" media-type="application/oebps-package+xml"/></rootfiles></container>').encode()
    creator = '<dc:creator>' + _xml_text(author) + '</dc:creator>' if author is not None else ''
    manifest = ['<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>']
    spine = []
    documents = []
    for index, (heading, paragraphs) in enumerate(clean, 1):
        name = 'chapter-%03d.xhtml' % index
        manifest.append('<item id="c%03d" href="%s" media-type="application/xhtml+xml"/>' % (index, name))
        spine.append('<itemref idref="c%03d"/>' % index)
        documents.append(('OEBPS/' + name, _document(language, heading, paragraphs)))
    package = ('<?xml version="1.0" encoding="UTF-8"?>\n<package xmlns="' + OPF +
        '" version="3.0" unique-identifier="pub-id" xml:lang="' + language + '"><metadata xmlns:dc="' + DC +
        '"><dc:identifier id="pub-id">' + _xml_text(identifier) + '</dc:identifier><dc:title>' + _xml_text(title) +
        '</dc:title><dc:language>' + language + '</dc:language>' + creator +
        '<meta property="dcterms:modified">' + modified + '</meta></metadata><manifest>' + ''.join(manifest) +
        '</manifest><spine>' + ''.join(spine) + '</spine></package>').encode('utf-8')
    links = ''.join('<li><a href="chapter-%03d.xhtml">%s</a></li>' % (index, _xml_text(heading))
                    for index, (heading, _) in enumerate(clean, 1))
    nav = ('<?xml version="1.0" encoding="UTF-8"?>\n<html xmlns="' + XHTML + '" xmlns:epub="' + EPUB_OPS +
        '" lang="' + language + '" xml:lang="' + language + '"><head><title>' + _xml_text(title) +
        '</title></head><body><nav epub:type="toc" id="toc"><h1>' + _xml_text(title) +
        '</h1><ol>' + links + '</ol></nav></body></html>').encode('utf-8')
    members = [('mimetype', b'application/epub+zip'), ('META-INF/container.xml', container),
               ('OEBPS/package.opf', package), ('OEBPS/nav.xhtml', nav)] + documents
    rows = [(_zip_info(name, stored=name == 'mimetype'), payload) for name, payload in members]
    result = _pack(rows)
    extract_epub(result)
    _verify_created(result, title, modified, [heading for heading, _ in clean])
    _tick(checkpoint)
    return result


def _verify_created(data, title, modified, headings):
    parts = archive(data)
    package = xml(parts['OEBPS/package.opf'], '{' + OPF + '}package')
    if package.get('version') != '3.0' or package.get('unique-identifier') != 'pub-id':
        fail('epub_create_verification')
    dates = package.findall('.//{' + OPF + '}meta[@property="dcterms:modified"]')
    if len(dates) != 1 or dates[0].text != modified:
        fail('epub_create_verification')
    nav = xml(parts['OEBPS/nav.xhtml'], '{' + XHTML + '}html')
    toc = nav.findall('.//{' + XHTML + '}nav')
    if len(toc) != 1 or toc[0].get('{' + EPUB_OPS + '}type') != 'toc':
        fail('epub_create_verification')
    anchors = toc[0].findall('.//{' + XHTML + '}a')
    expected = ['chapter-%03d.xhtml' % index for index in range(1, len(headings) + 1)]
    if ([row.get('href') for row in anchors] != expected or
            [''.join(row.itertext()) for row in anchors] != headings):
        fail('epub_create_verification')
    if nav.find('.//{' + XHTML + '}head/{' + XHTML + '}title').text != title:
        fail('epub_create_verification')


def _package(parts):
    container = xml(parts.get('META-INF/container.xml', b''), '{' + CONTAINER + '}container')
    rootfiles = container.findall('{' + CONTAINER + '}rootfiles')
    if container.get('version') != '1.0' or len(rootfiles) != 1 or len(rootfiles[0]) != 1:
        fail('epub_package_ambiguous')
    rootfile = rootfiles[0][0]
    package_path = local_path('', rootfile.get('full-path'))
    package = xml(parts.get(package_path, b''), '{' + OPF + '}package')
    manifests = package.findall('{' + OPF + '}manifest')
    spines = package.findall('{' + OPF + '}spine')
    if len(manifests) != 1 or len(spines) != 1:
        fail('epub_manifest_or_spine')
    items = {}
    for item in manifests[0]:
        path = local_path(posixpath.dirname(package_path), item.get('href'))
        items[item.get('id')] = (path, item.get('media-type'))
    spine = [items[row.get('idref')][0] for row in spines[0]]
    return package_path, package, items, spine


def _xml_spans(data):
    xml(data)
    parser = expat.ParserCreate(namespace_separator='}')
    parser.buffer_text = True
    stack = []
    root = None
    spans = {}
    count = 0
    def deny(*args):
        fail('epub_edit_xml_feature_unsupported')
    parser.StartDoctypeDeclHandler = deny
    parser.EntityDeclHandler = deny
    parser.ExternalEntityRefHandler = deny
    parser.ProcessingInstructionHandler = deny
    parser.SetParamEntityParsing(expat.XML_PARAM_ENTITY_PARSING_NEVER)
    def name(value):
        return '{' + value if '}' in value else value
    def start(tag, attrs):
        nonlocal root, count
        count += 1
        if count > 20_000 or len(stack) >= 64 or len(attrs) > 64:
            fail('epub_xml_structure_limit')
        node = ET.Element(name(tag), {name(key): value for key, value in attrs.items()})
        if stack:
            stack[-1].append(node)
        elif root is None:
            root = node
        else:
            fail('epub_xml_malformed')
        spans[node] = [parser.CurrentByteIndex, None]
        stack.append(node)
    def end(tag):
        if not stack:
            fail('epub_xml_malformed')
        node = stack.pop()
        spans[node][1] = parser.CurrentByteIndex
    def chars(value):
        if not stack:
            if value.strip():
                fail('epub_xml_malformed')
            return
        node = stack[-1]
        if len(node):
            node[-1].tail = (node[-1].tail or '') + value
        else:
            node.text = (node.text or '') + value
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = chars
    try:
        parser.Parse(data, True)
    except EPUBError:
        raise
    except (expat.ExpatError, UnicodeError, LookupError, ValueError):
        fail('epub_xml_malformed')
    if root is None or stack:
        fail('epub_xml_malformed')
    return root, spans


def _inner(data, span):
    start, end = span
    if start is None or end is None or not 0 <= start < end <= len(data) or data[end:end + 2] != b'</':
        fail('epub_edit_lexical_target')
    quote = None
    for position in range(start, end):
        value = data[position]
        if quote is not None:
            if value == quote:
                quote = None
        elif value in (34, 39):
            quote = value
        elif value == 62:
            return position + 1, end
    fail('epub_edit_lexical_target')


def _css_guard(value):
    # No CSS tokenizer is available in this bounded profile. Refuse escapes
    # and comments rather than allow them to disguise URL/active tokens.
    if ('\\' in value or '/*' in value or
            re.search(r'url\s*\(|@import|expression\s*\(', value, re.I)):
        fail('epub_edit_external_content')


def _content_guard(root, resource, parts, media_by_path):
    active = {'script', 'iframe', 'object', 'embed', 'form', 'animate', 'animatemotion', 'animatetransform', 'set', 'discard', 'trigger', 'handler'}
    for node in root.iter():
        if not isinstance(node.tag, str):
            fail('epub_edit_active_content')
        local = node.tag.rsplit('}', 1)[-1].lower()
        if local in active:
            fail('epub_edit_active_content')
        if local == 'style':
            _css_guard(node.text or '')
        if local == 'meta' and node.get('http-equiv', '').strip().lower() == 'refresh':
            fail('epub_edit_active_content')
        for key, value in node.attrib.items():
            attr = key.rsplit('}', 1)[-1].lower()
            if attr.startswith('on') or attr in ('srcdoc', 'srcset', 'imagesrcset'):
                fail('epub_edit_active_content')
            if key == '{http://www.w3.org/XML/1998/namespace}base':
                fail('epub_edit_external_content')
            if attr == 'style':
                _css_guard(value)
            if attr not in ('src', 'href', 'action', 'poster'):
                continue
            try:
                url = urlsplit(value.strip())
                path = unquote(url.path, encoding='utf-8', errors='strict')
            except (ValueError, UnicodeError):
                fail('epub_resource_path')
            if url.scheme or url.netloc or url.query or path.startswith('/') or value.strip().startswith('//'):
                fail('epub_edit_external_content')
            if path:
                target = local_path(posixpath.dirname(resource), path)
                if target not in parts or target not in media_by_path:
                    fail('epub_resource_missing_or_duplicate')
                if (local == 'link' and 'stylesheet' in node.get('rel', '').lower().split() and
                        media_by_path[target] != 'text/css'):
                    fail('epub_edit_resource_type_unsupported')


def _edit_package_guard(parts, package, items):
    # The reader is intentionally permissive about omitted non-text semantics.
    # A writer must not propagate ambiguous required EPUB3 metadata/navigation.
    metadata = package.findall('{' + OPF + '}metadata')
    if len(metadata) != 1:
        fail('epub_edit_metadata_unsupported')
    for tag in ('identifier', 'title', 'language'):
        nodes = metadata[0].findall('{' + DC + '}' + tag)
        if not nodes or any(not (node.text or '').strip() or len(node) for node in nodes):
            fail('epub_edit_metadata_unsupported')
        if tag == 'language':
            for node in nodes:
                _language(node.text)
    uid = package.get('unique-identifier')
    identifiers = metadata[0].findall('{' + DC + '}identifier')
    if not uid or sum(node.get('id') == uid for node in identifiers) != 1:
        fail('epub_edit_metadata_unsupported')
    dates = metadata[0].findall('{' + OPF + '}meta[@property="dcterms:modified"]')
    if len(dates) != 1:
        fail('epub_edit_modified_metadata')
    _modified(dates[0].text or '')
    manifest = package.find('{' + OPF + '}manifest')
    navigation = [node for node in manifest if 'nav' in node.get('properties', '').split()]
    if len(navigation) != 1:
        fail('epub_edit_navigation_unsupported')
    path, media = items[navigation[0].get('id')]
    if media != 'application/xhtml+xml':
        fail('epub_edit_navigation_unsupported')
    root = xml(parts[path], '{' + XHTML + '}html')
    toc = [node for node in root.iter('{' + XHTML + '}nav')
           if 'toc' in node.get('{' + EPUB_OPS + '}type', '').split()]
    if len(toc) != 1 or len(toc[0].findall('{' + XHTML + '}ol')) != 1:
        fail('epub_edit_navigation_unsupported')
    anchors = toc[0].findall('.//{' + XHTML + '}a')
    if not anchors or any(not node.get('href') or not ''.join(node.itertext()).strip() for node in anchors):
        fail('epub_edit_navigation_unsupported')


def _edit_guards(parts, items):
    if any(name.casefold() in ('meta-inf/signatures.xml', 'meta-inf/encryption.xml', 'meta-inf/rights.xml') for name in parts):
        fail('epub_edit_signed_or_encrypted')
    media_by_path = dict(items.values())
    passive_media = {'application/xhtml+xml', 'image/svg+xml', 'text/css',
        'image/jpeg', 'image/png', 'image/gif', 'image/webp',
        'font/otf', 'font/ttf', 'font/woff', 'font/woff2',
        'application/font-sfnt', 'application/font-woff', 'application/vnd.ms-opentype',
        'audio/mpeg', 'audio/mp4', 'video/mp4', 'video/h264'}
    for path, media in items.values():
        if not isinstance(media, str):
            fail('epub_manifest_item')
        normalized = media.lower().split(';', 1)[0].strip()
        if normalized in ('text/javascript', 'application/javascript', 'application/ecmascript', 'text/ecmascript'):
            fail('epub_edit_active_content')
        if media != normalized or normalized not in passive_media:
            fail('epub_edit_resource_type_unsupported')
        if normalized == 'application/xhtml+xml':
            root, _ = _xml_spans(parts[path])
            if root.tag != '{' + XHTML + '}html':
                fail('epub_xml_root')
            _, _, remote = document_text(parts[path])
            if remote:
                fail('epub_edit_external_content')
            _content_guard(root, path, parts, media_by_path)
        elif normalized == 'image/svg+xml':
            root, _ = _xml_spans(parts[path])
            _content_guard(root, path, parts, media_by_path)
        elif normalized == 'text/css':
            try:
                css = parts[path].decode('utf-8')
            except UnicodeError:
                fail('epub_edit_external_content')
            _css_guard(css)


def _zip_metadata(row):
    return (row.filename, row.date_time, row.compress_type, row.CRC, row.file_size,
            row.comment, row.extra, row.internal_attr, row.external_attr, row.create_system,
            row.create_version, row.extract_version, row.reserved, row.flag_bits, row.volume)


def _preserved_zip_metadata(data, rows, parts, replacements, comment):
    compressed_sizes_match = True
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        checked = archive.infolist()
        if archive.comment != comment or [row.filename for row in checked] != [row.filename for row in rows]:
            fail('epub_edit_verification_failed')
        for before, after in zip(rows, checked):
            if before.filename in replacements:
                continue
            if (_zip_metadata(before) != _zip_metadata(after)
                    or parts.get(before.filename, b'') != archive.read(after)):
                fail('epub_edit_preservation_failed')
            compressed_sizes_match &= before.compress_size == after.compress_size
    return compressed_sizes_match


def _rebuild(data, replacements, checkpoint=None):
    with zipfile.ZipFile(io.BytesIO(data)) as source:
        rows = source.infolist()
        comment = source.comment
        for row in rows:
            if row.flag_bits & ~0x800 or row.header_offset + 30 > len(data):
                fail('epub_edit_zip_metadata_unsupported')
            try:
                signature, version, flags, compression, raw_time, raw_date, crc, compressed, uncompressed, name_size, extra_size = struct.unpack_from('<4s5H3I2H', data, row.header_offset)
            except struct.error:
                fail('epub_edit_zip_metadata_unsupported')
            year, month, day, hour, minute, second = row.date_time
            expected_time = (hour << 11) | (minute << 5) | (second // 2)
            expected_date = ((year - 1980) << 9) | (month << 5) | day
            extra_start = row.header_offset + 30 + name_size
            if (signature != b'PK\x03\x04' or version != row.extract_version or flags != row.flag_bits or
                    compression != row.compress_type or raw_time != expected_time or raw_date != expected_date or
                    crc != row.CRC or compressed != row.compress_size or uncompressed != row.file_size or
                    data[extra_start:extra_start + extra_size] != row.extra):
                fail('epub_edit_zip_metadata_unsupported')
        parts = {row.filename: source.read(row) for row in rows if not row.is_dir()}
    output = []
    for row in rows:
        payload = replacements.get(row.filename, parts.get(row.filename, b''))
        output.append((copy.copy(row), payload))
    result = _pack(output, comment=comment)
    copied_compressed_members = False
    if not _preserved_zip_metadata(result, rows, parts, replacements, comment):
        # ZipFile may use a different compression level for unselected members.
        # Reuse the bounded classic ZIP editor to copy their local records.
        from tools.scoped_legacy_openoffice import LegacyOpenOfficeError
        from tools.scoped_legacy_openoffice_write import _rewrite
        try:
            # The EPUB reader skips directories. Check their empty streams
            # with its bounded inflater before the shared editor reads them.
            with zipfile.ZipFile(io.BytesIO(data)) as source:
                for row in source.infolist():
                    if row.is_dir():
                        read_member(source, data, row)
            result = _rewrite(data, replacements, checkpoint)
        except (zipfile.BadZipFile, struct.error, zlib.error):
            fail('epub_edit_zip_metadata_unsupported')
        except LegacyOpenOfficeError as exc:
            if exc.code == 'legacy_output_limit':
                fail('epub_output_limit')
            fail('epub_edit_preservation_failed')
        if not _preserved_zip_metadata(result, rows, parts, replacements, comment):
            fail('epub_edit_preservation_failed')
        copied_compressed_members = True
    extract_epub(result)
    return result, copied_compressed_members


def edit_epub(data, spec, *, checkpoint=None):
    if type(spec) is not dict or set(spec) != {
            'source', 'source_sha256', 'chapter', 'resource', 'paragraph', 'old_text', 'new_text', 'modified'}:
        fail('epub_edit_schema')
    if type(spec['chapter']) is not int or isinstance(spec['chapter'], bool) or spec['chapter'] < 1:
        fail('epub_edit_target')
    if type(spec['paragraph']) is not int or isinstance(spec['paragraph'], bool) or spec['paragraph'] < 1:
        fail('epub_edit_target')
    resource = _text(spec['resource'], 512)
    old = _text(spec['old_text'], MAX_PARAGRAPH)
    new = _text(spec['new_text'], MAX_PARAGRAPH)
    modified = _modified(spec['modified'])
    if old == new:
        fail('epub_edit_no_change')
    extract_epub(data)
    parts = archive(data)
    package_path, package, items, spine = _package(parts)
    if package.get('version') != '3.0':
        fail('epub_edit_version_unsupported')
    _edit_package_guard(parts, package, items)
    _edit_guards(parts, items)
    if spec['chapter'] > len(spine) or spine[spec['chapter'] - 1] != resource:
        fail('epub_edit_target')
    if spine.count(resource) != 1 or resource not in parts:
        fail('epub_edit_ambiguous_target')
    target_root, target_spans = _xml_spans(parts[resource])
    if target_root.tag != '{' + XHTML + '}html':
        fail('epub_xml_root')
    paragraphs = list(target_root.iter('{' + XHTML + '}p'))
    if spec['paragraph'] > len(paragraphs):
        fail('epub_edit_target')
    paragraph = paragraphs[spec['paragraph'] - 1]
    if len(paragraph) or ''.join(paragraph.itertext()) != old:
        fail('epub_edit_plain_paragraph_required')
    begin, end = _inner(parts[resource], target_spans[paragraph])
    if b'<' in parts[resource][begin:end]:
        fail('epub_edit_plain_paragraph_required')
    package_root, package_spans = _xml_spans(parts[package_path])
    dates = [node for node in package_root.iter('{' + OPF + '}meta') if node.get('property') == 'dcterms:modified']
    if len(dates) != 1 or len(dates[0]):
        fail('epub_edit_modified_metadata')
    date = dates[0]
    _modified(date.text or '')
    date_begin, date_end = _inner(parts[package_path], package_spans[date])
    if b'<' in parts[package_path][date_begin:date_end]:
        fail('epub_edit_modified_metadata')
    changed_resource = parts[resource][:begin] + _xml_text(new).encode('utf-8') + parts[resource][end:]
    changed_package = parts[package_path][:date_begin] + modified.encode() + parts[package_path][date_end:]
    if len(changed_resource) > MAX_PART or len(changed_package) > MAX_PART:
        fail('epub_expansion_limit')
    result, copied_compressed_members = _rebuild(
        data, {resource: changed_resource, package_path: changed_package}, checkpoint)
    checked = archive(result)
    checked_root, _ = _xml_spans(checked[resource])
    checked_paragraphs = list(checked_root.iter('{' + XHTML + '}p'))
    if len(checked_paragraphs) != len(paragraphs) or ''.join(checked_paragraphs[spec['paragraph'] - 1].itertext()) != new:
        fail('epub_edit_verification_failed')
    checked_package = xml(checked[package_path], '{' + OPF + '}package')
    checked_dates = checked_package.findall('.//{' + OPF + '}meta[@property="dcterms:modified"]')
    if len(checked_dates) != 1 or checked_dates[0].text != modified:
        fail('epub_edit_verification_failed')
    _tick(checkpoint)
    receipt = {
        'edit_mode': 'one_plain_spine_XHTML_paragraph_and_explicit_modified',
        'changed_members': sorted(name for name in (resource, package_path)
                                  if parts[name] != checked[name]),
        'unselected_member_count': len(parts) - 2,
        'unselected_uncompressed_member_bytes_preserved': True,
        'unselected_zip_entry_metadata_preserved': True,
        'unselected_compressed_bytes_preserved': copied_compressed_members,
        'raw_zip_bytes_preserved': False,
    }
    return result, receipt
