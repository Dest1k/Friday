"""Bounded native ODS values and create-only cell revisions.

No Office, foreign formula execution, external reference resolution, or extraction.
Creation calculates only the declared bounded SUM/product subset. Reading keeps
formula strings and cached values separate. Unknown structures are disclosed.
"""
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation, localcontext
from io import BytesIO
import json
import re
import zipfile
import zlib
from xml.etree import ElementTree as ET
from xml.parsers import expat
from xml.sax.saxutils import escape, quoteattr

from tools.scoped_presentation import Package, PresentationError, q, xml_root
from tools.scoped_odt import _text, _count

O = 'urn:oasis:names:tc:opendocument:xmlns:office:1.0'
META = 'urn:oasis:names:tc:opendocument:xmlns:meta:1.0'
T = 'urn:oasis:names:tc:opendocument:xmlns:text:1.0'
TB = 'urn:oasis:names:tc:opendocument:xmlns:table:1.0'
M = 'urn:oasis:names:tc:opendocument:xmlns:manifest:1.0'
ST = 'urn:oasis:names:tc:opendocument:xmlns:style:1.0'
NUM = 'urn:oasis:names:tc:opendocument:xmlns:datastyle:1.0'
XL = 'http://www.w3.org/1999/xlink'
OF = 'urn:oasis:names:tc:opendocument:xmlns:of:1.2'
CALCEXT = 'urn:org:documentfoundation:names:experimental:calc:xmlns:calcext:1.0'
MIME = 'application/vnd.oasis.opendocument.spreadsheet'
MIMES = {'ods': MIME, 'ots': MIME + '-template'}
MAX_CELLS = 4096
MAX_TEXT = 100000
MAX_ROWS = 1048576
MAX_COLS = 16384
MAX_READ_OUTPUT = 900000
_LITERAL_WHITESPACE = {' ': 's', '\t': 'tab', '\n': 'line-break'}
_LITERAL_WHITESPACE_TAGS = {q(T, name) for name in _LITERAL_WHITESPACE.values()}


class ODSError(ValueError):
    pass


def fail(code):
    raise ODSError(code)


def tick(checkpoint):
    if checkpoint is not None:
        checkpoint()


def active_formula(value):
    # Formula-bearing names, validations and table columns are just as inert
    # here as ordinary cells. Do not silently carry their external behavior
    # through a write merely because they use a different XML field.
    value = value or ''
    return (('|' in value and '!' in value)
            or bool(re.search(r'(?i)(?:\b(?:WEBSERVICE|DDE|HYPERLINK|RTD)\s*\(|(?:https?|file|ftp):)', value)))


def decimal(raw):
    if not isinstance(raw, str) or not re.fullmatch(r'-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[Ee][+-]?[0-9]+)?', raw) or len(raw) > 128:
        fail('invalid_numeric_value')
    try:
        value = Decimal(raw)
    except InvalidOperation:
        fail('invalid_numeric_value')
    if not value.is_finite() or value.adjusted() not in range(-300, 301):
        fail('numeric_value_limit')
    return value


def colname(number):
    text = ''
    while number:
        number, part = divmod(number - 1, 26)
        text = chr(65 + part) + text
    return text


def address(raw):
    if not isinstance(raw, str):
        fail('invalid_cell_address')
    match = re.fullmatch(r'([A-Z]{1,3})([1-9][0-9]{0,6})', raw)
    if not match:
        fail('invalid_cell_address')
    column = 0
    for char in match[1]:
        column = column * 26 + ord(char) - 64
    row = int(match[2])
    if column > MAX_COLS or row > MAX_ROWS:
        fail('invalid_cell_address')
    return row, column


def _empty_forms(node):
    # The sole inert Calc forms scaffold; all attributes and content are closed.
    return (not len(node) and node.attrib == {
        '{urn:oasis:names:tc:opendocument:xmlns:form:1.0}automatic-focus':'false',
        '{urn:oasis:names:tc:opendocument:xmlns:form:1.0}apply-design-mode':'false'}
        and node.text in (None,'') and node.tail in (None,''))


class Spreadsheet(Package):
    def __init__(self, data, format='ods', checkpoint=None):
        if format not in (*MIMES, 'fods'):
            fail('unsupported_spreadsheet_format')
        tick(checkpoint)
        if format == 'fods':
            if not isinstance(data, bytes) or not 1 <= len(data) <= 1000000:
                fail('input_limit')
            try:
                root = xml_root(data)
                stack = [(root, 1)]; count = 0
                while stack:
                    node, depth = stack.pop(); count += 1
                    if depth > 64 or count > 50000 or len(node.attrib) > 64:
                        fail('xml_structure_limit')
                    stack.extend((child, depth+1) for child in node)
            except (PresentationError, ET.ParseError, UnicodeError) as error:
                raise ODSError('invalid_flat_spreadsheet') from error
            if (root.tag != q(O, 'document') or root.get(q(O, 'mimetype')) != MIME
                    or root.get(q(O, 'version')) not in ('1.0','1.1','1.2','1.3')):
                fail('native_flat_spreadsheet_identity')
            self.parts = {'content.xml': data}; self.xml = {'content.xml': root}
            self.member_info = {}; self.unsupported = set(); self.checkpoint = checkpoint
        else:
            try:
                super().__init__(data)
                with zipfile.ZipFile(BytesIO(data)) as z:
                    if any(i.is_dir() and i.file_size for i in z.infolist()):
                        fail('nonempty_directory_member')
            except (PresentationError, zipfile.BadZipFile, ET.ParseError, UnicodeError,
                    EOFError, NotImplementedError, zlib.error) as error:
                raise ODSError('invalid_spreadsheet_package') from error
            self.checkpoint = checkpoint
            if self.parts.get('mimetype') != MIMES[format].encode() or self.member_info.get('mimetype') != (zipfile.ZIP_STORED, 0):
                fail('native_spreadsheet_identity')
            manifest = self.xml.get('META-INF/manifest.xml')
            if manifest is None or manifest.tag != q(M, 'manifest'):
                fail('spreadsheet_manifest_missing')
            paths = set(); media_types = {}
            for entry in manifest:
                if entry.tag != q(M, 'file-entry'):
                    fail('invalid_manifest_entry')
                path = entry.get(q(M, 'full-path'), '')
                if not path or path.casefold() in paths:
                    fail('duplicate_manifest_entry')
                paths.add(path.casefold())
                media_types[path] = entry.get(q(M, 'media-type'))
                if path == '/':
                    if entry.get(q(M, 'media-type')) != MIMES[format]:
                        fail('spreadsheet_manifest_type')
                else:
                    if path.startswith('/') or any(c in path for c in '\\:%?#') or any(ord(c) < 32 for c in path) or any(x in ('', '.', '..') for x in path.rstrip('/').split('/')):
                        fail('unsafe_manifest_entry')
                    if not path.endswith('/') and path not in self.parts:
                        fail('manifest_target_missing')
                if len(entry):
                    fail('encrypted_or_unknown_manifest')
            if not {'/', 'content.xml'} <= paths:
                fail('spreadsheet_manifest_incomplete')
            for part in ('content.xml', 'styles.xml', 'meta.xml', 'settings.xml'):
                if part in self.parts and media_types.get(part) != 'text/xml':
                    fail('spreadsheet_manifest_part_type')
            root = self.xml.get('content.xml')
            if root is None or root.tag != q(O, 'document-content'):
                fail('spreadsheet_content_missing')
        bodies = root.findall(q(O, 'body'))
        if len(bodies) != 1 or len(bodies[0]) != 1 or bodies[0][0].tag != q(O, 'spreadsheet'):
            fail('spreadsheet_body')
        self.body = bodies[0][0]
        self.sheets = self.body.findall(q(TB, 'table'))
        if not 1 <= len(self.sheets) <= 32:
            fail('sheet_count_limit')
        names = [sheet.get(q(TB, 'name')) for sheet in self.sheets]
        if any(not n or len(n) > 128 for n in names) or len(set(names)) != len(names):
            fail('ambiguous_sheet_name')
        self.unsupported = set(getattr(self, 'unsupported', ()))
        for name in self.parts:
            if name.lower().startswith(('basic/', 'scripts/', 'meta-inf/documentsignatures', 'meta-inf/macrosignatures')):
                self.unsupported.add('scripts_or_signatures')
        for name, tree in self.xml.items():
            tick(checkpoint)
            if name.lower().startswith(('basic/', 'scripts/', 'meta-inf/documentsignatures', 'meta-inf/macrosignatures')):
                self.unsupported.add('scripts_or_signatures')
            for node in tree.iter():
                uri = node.tag[1:].split('}', 1)[0] if node.tag.startswith('{') else ''
                if ('script' in uri or uri.endswith(':form:1.0') or node.tag.startswith((q(T, 'dde-'), q(TB, 'database-'))) or node.tag in
                    {q(TB, n) for n in ('table-source', 'cell-range-source', 'dde-links', 'dde-link', 'data-pilot-tables', 'tracked-changes')}
                    or node.tag == q(O, 'dde-source')
                    or (node.tag == q(O, 'scripts') and (len(node) or (node.text or '').strip()))):
                    self.unsupported.add('active_or_linked_content')
                if node.get(q(XL, 'href')) or node.get('{http://www.w3.org/XML/1998/namespace}base'):
                    self.unsupported.add('linked_or_embedded_content')
                if any(active_formula(node.get(q(TB, field))) for field in ('formula', 'expression')):
                    self.unsupported.add('active_or_external_formula_not_evaluated')

    def rows(self, sheet):
        def walk(parent):
            for child in parent:
                if child.tag == q(TB, 'table-row'):
                    yield child
                elif child.tag in {q(TB, n) for n in ('table-header-rows', 'table-row-group', 'table-rows')}:
                    yield from walk(child)
                elif child.tag == q(O,'forms') and _empty_forms(child):
                    continue
                elif child.tag not in {q(TB, n) for n in ('table-column', 'table-columns', 'table-column-group', 'table-header-columns', 'shapes', 'named-expressions')}:
                    self.unsupported.add('unread_sheet_structure')
        return walk(sheet)

    def cells(self, sheet, *, row_visibility=None):
        row_number = 1
        for row in self.rows(sheet):
            tick(self.checkpoint)
            repeats = _count(row.get(q(TB, 'number-rows-repeated'), '1'), MAX_ROWS)
            column = 1
            if row_number + repeats - 1 > MAX_ROWS:
                fail('row_limit')
            if row_visibility is not None:
                state = row.get(q(TB, 'visibility'), 'visible')
                last_row = row_number + repeats - 1
                if state in ('collapse', 'filter'):
                    if row_visibility and row_visibility[-1][1:] == (row_number - 1, state):
                        first_row = row_visibility[-1][0]
                        row_visibility[-1] = first_row, last_row, state
                    else:
                        row_visibility.append((row_number, last_row, state))
                elif state != 'visible':
                    self.unsupported.add('unknown_ods_row_visibility')
            for node in row:
                if node.tag not in (q(TB, 'table-cell'), q(TB, 'covered-table-cell')):
                    self.unsupported.add('unread_row_structure')
                    continue
                width = _count(node.get(q(TB, 'number-columns-repeated'), '1'), MAX_COLS)
                if column + width - 1 > MAX_COLS:
                    fail('column_limit')
                yield row_number, column, repeats, width, node, row
                column += width
            row_number += repeats

    def value(self, cell):
        kind = cell.get(q(O, 'value-type'))
        paragraphs = cell.findall(q(T, 'p'))
        pieces = []; size = 0
        for paragraph in paragraphs:
            piece = _text(paragraph, self)
            size += len(piece.encode('utf-8')) + bool(pieces)
            if size > MAX_TEXT:
                fail('cell_text_limit')
            pieces.append(piece)
        display = '\n'.join(pieces)
        value = None
        if kind in ('float', 'percentage', 'currency'):
            raw = cell.get(q(O, 'value'))
            decimal(raw)
            value = raw
        elif kind == 'string':
            value = cell.get(q(O, 'string-value'), display)
        elif kind == 'boolean':
            raw = cell.get(q(O, 'boolean-value'))
            if raw not in ('true', 'false'):
                fail('invalid_boolean_value')
            value = raw == 'true'
        elif kind in ('date', 'time'):
            value = cell.get(q(O, kind + '-value'))
            if not value or len(value) > 128:
                fail('invalid_temporal_value')
        elif kind in (None, 'void'):
            if display:
                self.unsupported.add('untyped_cell_display')
                value = display
        else:
            self.unsupported.add('unsupported_value_type')
        result = {'type': kind or 'blank', 'value': value}
        formula = cell.get(q(TB, 'formula'))
        if formula is not None:
            if len(formula) > 4096:
                fail('formula_text_limit')
            result.update(formula=formula, cache_status='cached_not_recalculated')
        if display:
            result['display'] = display
        if kind == 'currency':
            result['currency'] = cell.get(q(O, 'currency'))
        if cell.tag == q(TB, 'covered-table-cell'):
            result['covered'] = True
        return result


class SpreadsheetText(str):
    def __new__(cls, value, metadata):
        result = super().__new__(cls, value)
        result.extraction_metadata = metadata
        return result


def _stored_range(book, target):
    """Accept a bounded local rectangle, with known sheet names on both ends."""
    if not target or len(target.encode('utf-8')) > 512:
        raise ValueError
    left, right = target.split(':')

    def endpoint(token, inherited=None):
        if '.' in token:
            prefix, cell = token.rsplit('.', 1)
            label = prefix.removeprefix('$')
            if label.startswith("'") and label.endswith("'"):
                name = label[1:-1].replace("''", "'")
                if label != "'" + name.replace("'", "''") + "'":
                    raise ValueError
            elif label and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', label):
                name = label
            elif not prefix and inherited is not None:
                name = inherited
            else:
                raise ValueError
        else:
            name, cell = inherited, token
        if name not in {sheet.get(q(TB, 'name')) for sheet in book.sheets}:
            raise ValueError
        if not re.fullmatch(r'\$?[A-Z]{1,3}\$?[1-9][0-9]{0,6}', cell):
            raise ValueError
        return name, address(cell.replace('$', ''))

    sheet, (top, first) = endpoint(left)
    last_sheet, (bottom, last) = endpoint(right, sheet)
    if sheet != last_sheet or top > bottom or first > last:
        raise ValueError
    return sheet, first, last


def _stored_filter(node, first_column, last_column):
    """Expose a small declarative condition tree without applying it."""
    if node.attrib or (node.text or '').strip() or (node.tail or '').strip() or not len(node):
        raise ValueError
    parent, logic = node, None
    groups = {q(TB, 'filter-and'): 'and', q(TB, 'filter-or'): 'or'}
    if len(node) == 1 and node[0].tag in groups:
        parent = node[0]
        logic = groups[parent.tag]
        if parent.attrib or (parent.text or '').strip() or (parent.tail or '').strip():
            raise ValueError
    if not 1 <= len(parent) <= (16 if logic else 1):
        raise ValueError
    allowed = {q(TB, attr) for attr in ('field-number', 'operator', 'data-type', 'case-sensitive', 'value')}
    conditions = []
    for child in parent:
        if (child.tag != q(TB, 'filter-condition') or set(child.attrib) - allowed
                or (child.text or '').strip() or (child.tail or '').strip()):
            raise ValueError
        field = child.get(q(TB, 'field-number'), '')
        if not re.fullmatch(r'0|[1-9][0-9]{0,4}', field):
            raise ValueError
        field = int(field)
        column = first_column + field
        operator = child.get(q(TB, 'operator'))
        data_type = child.get(q(TB, 'data-type'))
        case_sensitive = child.get(q(TB, 'case-sensitive'))
        value = child.get(q(TB, 'value'))
        if (column > last_column or operator != '=' or data_type not in (None, 'text')
                or case_sensitive not in (None, 'true', 'false')
                or value is None or len(value.encode('utf-8')) > 256 or len(child) > 32):
            raise ValueError
        items = []
        for entry in child:
            member = entry.get(q(TB, 'value'))
            if (entry.tag != q(TB, 'filter-set-item') or set(entry.attrib) != {q(TB, 'value')}
                    or len(entry) or (entry.text or '').strip() or (entry.tail or '').strip()
                    or member is None or len(member.encode('utf-8')) > 256):
                raise ValueError
            items.append(member)
        if items and (items[0] != value or len(set(items)) != len(items)):
            raise ValueError
        record = {'field_number': field, 'column': colname(column), 'operator': operator, 'value': value}
        if items:
            record['set_items'] = items
        if data_type is not None:
            record['data_type'] = data_type
        if case_sensitive is not None:
            record['case_sensitive'] = case_sensitive == 'true'
        conditions.append(record)
    return {'logic': logic, 'conditions': conditions}


def _stored_database_ranges(book):
    """Yield only direct, independently identified local range records."""
    group_tag = q(TB, 'database-ranges')
    filter_tag = q(TB, 'filter')
    groups = book.body.findall(group_tag)
    filters = set(book.body.iter(filter_tag))
    if not groups and not filters:
        return
    incomplete = 'ods_saved_filter_conditions_not_inspected'
    if len(groups) != 1 or len(groups[0]) > 64 or groups[0].attrib or (groups[0].text or '').strip():
        book.unsupported.add(incomplete)
        return
    names = [entry.get(q(TB, 'name')) for entry in groups[0]]
    if len(set(names)) != len(names):
        book.unsupported.add(incomplete)
        return
    allowed = {q(TB, key) for key in ('name', 'target-range-address', 'display-filter-buttons')}
    for entry, name in zip(groups[0], names):
        tick(book.checkpoint)
        try:
            if (entry.tag != q(TB, 'database-range') or set(entry.attrib) - allowed
                    or not name or len(name.encode('utf-8')) > 128
                    or (entry.text or '').strip() or (entry.tail or '').strip()
                    or len(entry) > 1 or (len(entry) and entry[0].tag != filter_tag)):
                raise ValueError
            target = entry.get(q(TB, 'target-range-address'))
            sheet, first, last = _stored_range(book, target)
            buttons = entry.get(q(TB, 'display-filter-buttons'))
            if buttons not in (None, 'true', 'false'):
                raise ValueError
            saved = _stored_filter(entry[0], first, last) if len(entry) else None
            record = {'sheet': sheet, 'name': name, 'target_range': target, 'stored_filter': saved}
            if buttons is not None:
                record['display_filter_buttons'] = buttons == 'true'
            if saved is not None:
                filters.discard(entry[0])
        except ValueError:
            book.unsupported.add(incomplete)
        else:
            yield record
    if filters:
        book.unsupported.add(incomplete)


def _stored_horizontal_merges(name, parts):
    """Ground one-row anchors only when covered cells account for the full span."""
    result = []
    pending = None
    span_column = q(TB, 'number-columns-spanned')
    span_row = q(TB, 'number-rows-spanned')
    repeated = q(TB, 'number-columns-repeated')
    for row, column, height, width, cell in parts:
        if (cell.tail or '').strip():
            return None
        if cell.tag == q(TB, 'covered-table-cell'):
            if pending is None or height != 1 or (row, column) != pending[:2]:
                return None
            if set(cell.attrib) - {repeated} or len(cell) or (cell.text or '').strip():
                return None
            end, anchor = pending[2:]
            after = column + width
            if after > end:
                return None
            if after == end:
                result.append({'sheet': name, 'anchor': anchor, 'range': f'{anchor}:{colname(end-1)}{row}'})
                pending = None
            else:
                pending = row, after, end, anchor
            continue
        span = cell.get(span_column, '1')
        if (pending is not None or height != 1 or width != 1 or cell.get(span_row, '1') != '1'
                or not re.fullmatch(r'[1-9][0-9]{0,4}', span)):
            return None
        span = int(span)
        if span <= 1 or column + span - 1 > MAX_COLS:
            return None
        pending = row, column + 1, column + span, f'{colname(column)}{row}'
    return result if pending is None else None


def extract_spreadsheet(data, format='ods', *, checkpoint=None):
    book = Spreadsheet(data, format, checkpoint)
    rows = []
    visibility_by_sheet = []
    inspect_ods_layout = format == 'ods'
    merges = []
    merge_incomplete = False
    count = total = 0
    for sheet in book.sheets:
        name = sheet.get(q(TB, 'name'))
        rows.append('[SHEET ' + json.dumps(name, ensure_ascii=False) + ']')
        row_visibility = [] if inspect_ods_layout else None
        merge_parts = []
        matrix_spans = False
        if inspect_ods_layout and any(
            group.get(q(TB, 'display'), 'true') != 'true'
            for group in sheet.iter(q(TB, 'table-row-group'))
        ):
            book.unsupported.add('ods_row_group_visibility_not_inspected')
        for row, column, height, width, node, _ in book.cells(
            sheet, row_visibility=row_visibility
        ):
            value = book.value(node)
            if inspect_ods_layout and (
                q(TB, 'number-matrix-columns-spanned') in node.attrib
                or q(TB, 'number-matrix-rows-spanned') in node.attrib
            ):
                matrix_spans = True
            if inspect_ods_layout and (
                value.get('covered') or q(TB, 'number-columns-spanned') in node.attrib
                or q(TB, 'number-rows-spanned') in node.attrib
            ):
                if len(merge_parts) < MAX_CELLS:
                    merge_parts.append((row, column, height, width, node))
                else:
                    merge_incomplete = True
            if value['value'] is None and 'formula' not in value and not value.get('covered'):
                continue
            count += height * width
            if count > MAX_CELLS:
                fail('nonempty_cell_limit')
            for r in range(row, row + height):
                for c in range(column, column + width):
                    item = '[' + colname(c) + str(r) + ' ' + json.dumps(value, ensure_ascii=False, sort_keys=True) + ']'
                    total += len(item.encode('utf-8'))
                    if total > MAX_READ_OUTPUT:
                        fail('spreadsheet_output_limit')
                    rows.append(item)
        if row_visibility:
            visibility_by_sheet.append((name, row_visibility))
        if merge_parts:
            saved = None if matrix_spans else _stored_horizontal_merges(name, merge_parts)
            if saved is None:
                merge_incomplete = True
            else:
                merges.extend(saved)
    charts = []
    if any(node.get(q(XL, 'href'), '').startswith('./Charts/') for sheet in book.sheets for node in sheet.iter()):
        from tools.scoped_ods_chart import chart_records
        charts = chart_records(book)
    elif format == 'ods' and 'linked_or_embedded_content' in book.unsupported:
        from tools.scoped_ods_chart import read_calc_saved_charts
        charts = read_calc_saved_charts(book)
    for chart in charts:
        item = '[CHART ' + json.dumps(chart, ensure_ascii=False, sort_keys=True) + ']'
        total += len(item.encode('utf-8'))
        if total > MAX_READ_OUTPUT:
            fail('spreadsheet_output_limit')
        rows.append(item)
    for name, spans in visibility_by_sheet:
        for first_row, last_row, state in spans:
            item = '[ROW-VISIBILITY ' + json.dumps({
                'sheet': name,
                'first_row': first_row,
                'last_row': last_row,
                'stored_state': state,
            }, sort_keys=True) + ']'
            total += len(item.encode('utf-8')) + 1
            if total > MAX_READ_OUTPUT:
                book.unsupported.add('ods_row_visibility_output_limit')
                break
            rows.append(item)
        if total > MAX_READ_OUTPUT:
            break
    if inspect_ods_layout:
        if merge_incomplete or (merges and book.unsupported.intersection(
            ('unread_sheet_structure', 'unread_row_structure')
        )):
            book.unsupported.add('ods_merge_anchors_not_inspected')
            merges = []
        for kind, records, limit_reason in (
            ('DATABASE-RANGE', _stored_database_ranges(book), 'ods_saved_filter_output_limit'),
            ('MERGE', merges, 'ods_merge_output_limit'),
        ):
            for record in records:
                item = '[' + kind + ' ' + json.dumps(record, sort_keys=True) + ']'
                size = len(item.encode('utf-8')) + 1
                if total + size > MAX_READ_OUTPUT:
                    book.unsupported.add(limit_reason)
                    break
                total += size
                rows.append(item)
    metadata = dict(native_container=True, format=format, sheets=len(book.sheets), cells=count,
                    coverage='native_cells_values_formulas_and_cached_results; drawings_layout_not_covered',
                    formulas_evaluated=False, unsupported=sorted(book.unsupported))
    if charts:
        metadata.update(charts=len(charts), chart_cache='source_and_local_cache_match',
                        coverage='native_cells_values_formulas_cached_results_and_chart_source_cache; other_drawings_layout_not_covered')
    return SpreadsheetText('\n'.join(rows), metadata)


def _zip(parts):
    out = BytesIO()
    with zipfile.ZipFile(out, 'w') as z:
        for name, data in parts.items():
            z.writestr(name, data, compress_type=zipfile.ZIP_STORED if name == 'mimetype' else zipfile.ZIP_DEFLATED)
    result = out.getvalue()
    if len(result) > 1000000:
        fail('output_limit')
    return result


def _literal(value):
    """A paragraph's inner XML with explicit ODF whitespace; no namespace state."""
    if not isinstance(value, str) or len(value.encode('utf-8')) > MAX_TEXT:
        fail('invalid_text')
    if any(not (ord(c) in (9, 10, 13) or 32 <= ord(c) <= 0xD7FF or 0xE000 <= ord(c) <= 0xFFFD or 0x10000 <= ord(c) <= 0x10FFFF) for c in value):
        fail('invalid_text')
    return ''.join(f'<text:{_LITERAL_WHITESPACE[c]}/>' if c in _LITERAL_WHITESPACE
                   else '&#13;' if c == '\r' else escape(c) for c in value)


def create_spreadsheet(spec, *, checkpoint=None):
    # Reuse the product's bounded, explicit scalar/formula validation.
    from hermes_cli import friday_workspace_xlsx_table as table
    if not isinstance(spec, dict) or set(spec) != {'sheets'} or not isinstance(spec['sheets'], list):
        fail('ods_create_schema')
    if any(not isinstance(s, dict) or set(s) != {'name', 'rows'} for s in spec['sheets']):
        fail('ods_create_schema')
    try:
        sheets, _, _ = table.normalize_document(*table.create_document(spec))
    except table.TableRefused:
        fail('ods_create_values')
    dimensions = {s[0]: (len(s[1]), len(s[1][0])) for s in sheets}
    scalars = {}; plans = {}; waiting = {}; dependents = {}
    for name, rows in sheets:
        for r, row in enumerate(rows, 1):
            for c, (kind, value, fmt) in enumerate(row, 1):
                key = (name, r, c)
                if kind == 'number': scalars[key] = decimal(value)
                elif kind == 'formula':
                    multiply = re.fullmatch('(' + table.REF + r')\*(' + table.REF + ')', value)
                    total = re.fullmatch(r'SUM\((' + table.REF + '):(' + table.REF + r')\)', value, re.I)
                    if multiply:
                        deps = [table.reference(s, name, dimensions)[:3] for s in multiply.groups()]
                        operation = 'multiply'
                    elif total:
                        first = table.reference(total[1], name, dimensions)
                        last = table.reference(total[2], first[0], dimensions)
                        deps = [(first[0], rr, cc) for rr in range(first[1], last[1] + 1) for cc in range(first[2], last[2] + 1)]
                        operation = 'sum'
                    else: fail('ods_formula_unsupported')
                    plans[key] = operation, deps
    for key, (_, deps) in plans.items():
        missing = {dep for dep in deps if dep not in scalars}
        if not missing <= plans.keys(): fail('ods_formula_nonnumeric_dependency')
        waiting[key] = len(missing)
        for dep in missing: dependents.setdefault(dep, set()).add(key)
    ready = [key for key, count in waiting.items() if not count]
    with localcontext() as precision:
        precision.prec = 34
        while ready:
            tick(checkpoint); key = ready.pop(); operation, deps = plans[key]
            result = scalars[deps[0]] * scalars[deps[1]] if operation == 'multiply' else sum((scalars[d] for d in deps), Decimal(0))
            decimal(str(result)); scalars[key] = result
            for dependent in dependents.get(key, ()):
                waiting[dependent] -= 1
                if not waiting[dependent]: ready.append(dependent)
    if not plans.keys() <= scalars.keys(): fail('ods_formula_cycle')
    def ref(raw, current):
        name, row, col, rendered, explicit = table.reference(raw, current, dimensions)
        prefix = "'" + name.replace("'", "''") + "'" if explicit else ''
        return prefix + '.' + rendered
    def formula(raw, current):
        multiply = re.fullmatch('(' + table.REF + r')\*(' + table.REF + ')', raw)
        if multiply:
            return 'of:=[' + ref(multiply[1], current) + ']*[' + ref(multiply[2], current) + ']'
        total = re.fullmatch(r'SUM\((' + table.REF + '):(' + table.REF + r')\)', raw, re.I)
        if not total:
            fail('ods_formula_unsupported')
        first = table.reference(total[1], current, dimensions)
        second = table.reference(total[2], first[0], dimensions)
        left = ("'" + first[0].replace("'", "''") + "'") if first[4] else ''
        return 'of:=SUM([' + left + '.' + first[3] + ':.' + second[3] + '])'
    formats = sorted({fmt for _, rows in sheets for row in rows for kind, value, fmt in row if fmt != 'General'})
    styles = {fmt: 'ce' + str(i) for i, fmt in enumerate(formats)}
    content = ['<?xml version="1.0" encoding="UTF-8"?><office:document-content office:version="1.3" xmlns:office="'+O+'" xmlns:table="'+TB+'" xmlns:text="'+T+'" xmlns:of="'+OF+'" xmlns:style="'+ST+'" xmlns:number="'+NUM+'"><office:automatic-styles>']
    for fmt, name in styles.items():
        if fmt == 'dd.mm.yyyy':
            content.append('<number:date-style style:name="n'+name+'"><number:day number:style="long"/><number:text>.</number:text><number:month number:style="long"/><number:text>.</number:text><number:year number:style="long"/></number:date-style>')
        else:
            if not re.fullmatch(r'0(?:\.0{1,12})?', fmt): fail('number_format_unsupported')
            places = len(fmt.partition('.')[2])
            content.append('<number:number-style style:name="n'+name+'"><number:number number:min-integer-digits="1" number:decimal-places="'+str(places)+'"/></number:number-style>')
        content.append('<style:style style:name="'+name+'" style:family="table-cell" style:data-style-name="n'+name+'"/>')
    content.append('</office:automatic-styles><office:body><office:spreadsheet>')
    for name, rows in sheets:
        tick(checkpoint)
        content.append('<table:table table:name=' + quoteattr(name) + '>')
        content.append('<table:table-column table:number-columns-repeated="' + str(len(rows[0])) + '"/>')
        for row_index, values in enumerate(rows, 1):
            tick(checkpoint)
            content.append('<table:table-row>')
            for column_index, (kind, value, fmt) in enumerate(values, 1):
                attrs = ''; display = ''
                if kind == 'string':
                    attrs = ' office:value-type="string"'; display = _literal(value)
                elif kind == 'boolean':
                    attrs = ' office:value-type="boolean" office:boolean-value="' + ('true' if value == '1' else 'false') + '"'; display = value
                elif kind == 'date':
                    raw = (date(1899, 12, 30) + timedelta(days=int(value))).isoformat()
                    attrs = ' office:value-type="date" office:date-value="' + raw + '"'; display = raw
                elif kind == 'number':
                    attrs = ' office:value-type="float" office:value="' + value + '"'; display = value
                elif kind == 'formula':
                    calculated = format(scalars[name, row_index, column_index], 'f')
                    attrs = ' office:value-type="float" office:value="'+calculated+'" table:formula="' + escape(formula(value, name), {'"': '&quot;'}) + '"'
                    display = calculated
                if fmt in styles: attrs += ' table:style-name="' + styles[fmt] + '"'
                content.append('<table:table-cell'+attrs+'>' + ('<text:p>'+display+'</text:p>' if display else '') + '</table:table-cell>')
            content.append('</table:table-row>')
        content.append('</table:table>')
    content.append('</office:spreadsheet></office:body></office:document-content>')
    manifest = ('<?xml version="1.0" encoding="UTF-8"?><manifest:manifest xmlns:manifest="'+M+'" manifest:version="1.3"><manifest:file-entry manifest:full-path="/" manifest:media-type="'+MIME+'"/><manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/></manifest:manifest>').encode()
    result = _zip({'mimetype': MIME.encode(), 'content.xml': ''.join(content).encode(), 'META-INF/manifest.xml': manifest})
    Spreadsheet(result, checkpoint=checkpoint)
    return result


def _tag_end(raw, start):
    # A literal '>' inside a quoted attribute is not the end of its tag.
    quote = None
    for offset in range(start, len(raw)):
        char = raw[offset]
        if quote is not None:
            if char == quote: quote = None
        elif char in (34, 39): quote = char
        elif char == 62: return offset + 1
    fail('cell_span_invalid')


def _edited_cell_content(raw, display, *, literal_whitespace=False):
    """Keep comments at unambiguous cell/paragraph boundaries, byte for byte.

    The caller has already checked expanded names and plain paragraph content.
    Namespace processing is deliberately off for this inherited-prefix fragment.
    Comments between old text runs or among multiple paragraphs have no unique
    position in a replacement scalar; refuse those rather than relocate them.
    """
    parser = expat.ParserCreate()
    depth = 0; paragraphs = []; events = []; comments = 0
    body_begin = body_end = None; outside_text = False
    exact_whitespace = literal_whitespace or display is None
    outside_whitespace = ' \t\r\n' if exact_whitespace else None
    def begin(name, attrs):
        nonlocal depth, body_begin
        depth += 1
        offset = parser.CurrentByteIndex
        if depth == 1: body_begin = _tag_end(raw, offset)
        elif depth == 2: paragraphs.append([offset, _tag_end(raw, offset), None])
        elif (depth == 3 and literal_whitespace and not attrs
              and raw[offset:_tag_end(raw, offset)].endswith(b'/>')):
            # A literal space, tab, or line break is part of the old text run.
            # Require an empty tag so comments and other hidden payloads cannot be lost.
            events.append(('text', ''))
        else: fail('unsupported_target_content')
    def end(name):
        nonlocal depth, body_end
        offset = parser.CurrentByteIndex
        if depth == 2:
            start, opening, _ = paragraphs[-1]
            paragraphs[-1][2] = opening if raw[start:opening].rstrip().endswith(b'/>') else _tag_end(raw, offset)
        elif depth == 1: body_end = offset
        depth -= 1
    def text(value):
        nonlocal outside_text
        if depth == 2 and value: events.append(('text', value))
        elif depth == 1 and value.strip(outside_whitespace): outside_text = True
    def comment(value):
        nonlocal comments
        comments += 1
        offset = parser.CurrentByteIndex
        finish = raw.find(b'-->', offset) + 3
        if finish < offset + 7: fail('cell_span_invalid')
        if depth == 2: events.append(('comment', raw[offset:finish]))
        elif depth != 1: fail('unsupported_target_content')
    def refuse(*args): fail('active_xml')
    parser.StartElementHandler = begin; parser.EndElementHandler = end
    parser.CharacterDataHandler = text; parser.CommentHandler = comment
    parser.StartDoctypeDeclHandler = refuse; parser.EntityDeclHandler = refuse
    parser.ProcessingInstructionHandler = refuse
    try: parser.Parse(raw, True)
    except expat.ExpatError: fail('invalid_xml')
    if exact_whitespace and outside_text: fail('unsupported_target_content')
    literal = b'' if display is None else _literal(display).encode()
    if not comments:
        return b'' if display is None else b'<text:p>' + literal + b'</text:p>'
    if len(paragraphs) != 1 or outside_text: fail('unsupported_target_content')
    texts = [i for i, (kind, _) in enumerate(events) if kind == 'text']
    if events and not texts: fail('unsupported_target_content')
    first = texts[0] if texts else len(events)
    last = texts[-1] if texts else len(events)
    if any(kind == 'comment' and first < i < last for i, (kind, _) in enumerate(events)):
        fail('unsupported_target_content')
    before = b''.join(value for kind, value in events[:first] if kind == 'comment')
    after = b''.join(value for kind, value in events[last + 1:] if kind == 'comment')
    start, opening, finish = paragraphs[0]
    return (raw[body_begin:start] + b'<text:p>' + before + literal + after + b'</text:p>'
            + raw[finish:body_end])


def _cell_span(raw, wanted, *, reject_hidden=False):
    parser = expat.ParserCreate(namespace_separator='}')
    found = []; depth = 0; start = None; index = 0; target_depth = None
    def begin(name, attrs):
        nonlocal depth, start, index, target_depth
        depth += 1
        if name in (TB + '}table-cell', TB + '}covered-table-cell'):
            if index == wanted:
                start = parser.CurrentByteIndex; target_depth = depth
            index += 1
    def end(name):
        nonlocal depth, target_depth
        if target_depth == depth:
            offset = parser.CurrentByteIndex
            # Expat reports after a self-closing tag, before a normal end tag.
            empty = raw[start:_tag_end(raw, start)].rstrip().endswith(b'/>')
            finish = offset if empty else _tag_end(raw, offset)
            found.append((start, finish))
            target_depth = None
        depth -= 1
    def refuse(*args): fail('active_xml')
    parser.StartElementHandler = begin; parser.EndElementHandler = end
    parser.StartDoctypeDeclHandler = refuse; parser.EntityDeclHandler = refuse
    parser.ProcessingInstructionHandler = refuse
    def comment(value):
        # ElementTree omits comments; a replaced cell must not silently lose them.
        if reject_hidden and target_depth is not None:
            fail('unsupported_target_content')
    parser.CommentHandler = comment
    try: parser.Parse(raw, True)
    except expat.ExpatError: fail('invalid_xml')
    if len(found) != 1: fail('cell_span_missing')
    return found[0]


def _decrement_cell_count(raw, previous_count, checkpoint):
    # Splice the admitted Calc statistic while preserving its lexical XML.
    parser = expat.ParserCreate(namespace_separator='}')
    parser.namespace_prefixes = True
    element = [META, 'document-statistic']
    attribute_prefix = META + '}cell-count}'
    attribute = re.compile(rb'''[ \t\r\n]+([^ \t\r\n<>=/'"]+)[ \t\r\n]*=[ \t\r\n]*(?:"([^"]*)"|'([^']*)')''')
    value_span = None

    def start(name, attrs):
        nonlocal value_span
        if name.split('}', 2)[:2] != element:
            return
        tick(checkpoint)
        matches = [key for key in attrs if key.startswith(attribute_prefix)]
        if value_span is not None or len(matches) != 1 or attrs[matches[0]] != str(previous_count):
            fail('rich_preservation_verification_failed')
        lexical = (matches[0][len(attribute_prefix):] + ':cell-count').encode('utf-8')
        begin = parser.CurrentByteIndex
        encoding = {b'<\0': 'utf-16-le', b'\0<': 'utf-16-be'}.get(raw[begin:begin + 2])
        # Expat can admit BOM-less UTF-16 even in the existing bounded profile.
        # Tokenize that opening tag as UTF-8 and translate its value span back.
        markup, start = raw, begin
        if encoding is not None:
            markup, start = raw[begin:].decode(encoding).encode('utf-8'), 0
        end = _tag_end(markup, start)
        for match in attribute.finditer(markup, start, end):
            if match[1] == lexical:
                first, last = match.span(2 if match[2] is not None else 3)
                if encoding is not None:
                    first = begin + len(markup[:first].decode('utf-8').encode(encoding))
                    last = begin + len(markup[:last].decode('utf-8').encode(encoding))
                value_span = first, last, encoding or 'ascii'
                return
        fail('rich_preservation_verification_failed')

    def refuse_declaration(*args):
        fail('active_xml')

    parser.StartElementHandler = start
    parser.StartDoctypeDeclHandler = refuse_declaration
    parser.EntityDeclHandler = refuse_declaration
    try:
        parser.Parse(raw, True)
    except expat.ExpatError:
        fail('invalid_xml')
    if value_span is None or previous_count < 1:
        fail('rich_preservation_verification_failed')
    begin, end, encoding = value_span
    return raw[:begin] + str(previous_count - 1).encode(encoding) + raw[end:]


def _rich_edit_profile(data, checkpoint):
    # Lazy imports avoid the profiles -> ODS -> rich/conversion import cycle.
    # The projection is admission evidence only; edits use the ORIGINAL bytes.
    from tools.scoped_spreadsheet_rich import prepare_ods, validate_references
    from tools.scoped_spreadsheet_conversion import _scalar_inventory, evaluate
    try:
        projected, signature = prepare_ods(data, checkpoint=checkpoint)
        if not getattr(signature, 'native_calc_profile', False):
            fail('unsupported_preserving_edit')
        actual = _scalar_inventory(projected, 'ods', checkpoint, True, signature)
        evaluate(actual, checkpoint=checkpoint)
        # Same-format scalar edits preserve formula/chart caches without updating
        # them. Keep every reference check, but do not require cache freshness.
        validate_references(tuple(signature), actual)
        return signature, actual
    except ODSError:
        raise
    except (KeyError, IndexError, TypeError, ValueError, OverflowError, ET.ParseError):
        fail('rich_edit_malformed_package')


def _existing_plain_calc_count(data, book, checkpoint):
    metadata = book.xml.get('meta.xml')
    if metadata is None:
        return None
    statistics = metadata.findall(q(O, 'meta') + '/' + q(META, 'document-statistic'))
    if len(statistics) != 1 or q(META, 'cell-count') not in statistics[0].attrib:
        return None
    from tools.scoped_spreadsheet_conversion import ConversionRefused, inventory
    # Only the retained Calc fallback binds its stored count to the inventory.
    try:
        inventory(data, 'ods', checkpoint=checkpoint, source_profile=False)
    except ConversionRefused:
        pass
    else:
        return None
    try:
        previous = inventory(data, 'ods', checkpoint=checkpoint).counts()['nonempty_cells']
    except ConversionRefused:
        return None
    if statistics[0].get(q(META, 'cell-count')) == str(previous):
        return previous
    return None


def _rich_edit_validation(book, signature, sheet, target, row, column, value):
    name = target.get(q(TB, 'content-validation-name'))
    bound = [payload for feature, scope, payload in signature
             if feature == 'validation' and scope == sheet.get(q(TB, 'name'))
             and payload[0][1] <= row <= payload[0][3]
             and payload[0][2] <= column <= payload[0][4]]
    if not name:
        if bound: fail('ambiguous_target_validation')
        return
    definitions = [node for group in book.body.findall(q(TB, 'content-validations'))
                   for node in group if node.get(q(TB, 'name')) == name]
    if len(definitions) != 1 or len(bound) != 1:
        fail('ambiguous_target_validation')
    match = re.fullmatch(r'of:cell-content-is-whole-number\(\) and cell-content-is-between\((-?[0-9]+),(-?[0-9]+)\)',
                         definitions[0].get(q(TB, 'condition'), ''))
    if not match or tuple(decimal(v) for v in match.groups()) != bound[0][1:3]:
        fail('ambiguous_target_validation')
    if value is None:
        if not bound[0][3]:
            fail('cell_validation_failed')
        return
    number = decimal(value)
    if number != number.to_integral_value() or not bound[0][1] <= number <= bound[0][2]:
        fail('cell_validation_failed')


def _write_edit_archive(data, changed_parts, checkpoint):
    out = BytesIO()
    with zipfile.ZipFile(BytesIO(data)) as source, zipfile.ZipFile(out, 'w') as dest:
        dest.comment = source.comment
        for info in source.infolist():
            tick(checkpoint)
            name = info.filename
            dest.writestr(info, changed_parts[name] if name in changed_parts else source.read(info))
    return out.getvalue()


def edit_spreadsheet(data, spec, *, format='ods', checkpoint=None, allow_numeric_clear=True):
    if not isinstance(spec, dict) or set(spec) != {'sheet', 'cell', 'expected', 'value'}:
        fail('ods_edit_schema')
    if not isinstance(spec['sheet'], str): fail('ods_edit_schema')
    book = Spreadsheet(data, format, checkpoint=checkpoint)
    rich_profile = None
    constraints = any(n.tag in {q(TB, k) for k in ('named-expressions', 'database-ranges', 'content-validations')}
                      and (n.tag != q(TB, 'named-expressions') or n.attrib or len(n)
                           or n.text not in (None, '') or n.tail not in (None, ''))
                      for n in book.xml['content.xml'].iter())
    if book.unsupported or constraints:
        if format != 'ods': fail('unsupported_preserving_edit')
        rich_profile = _rich_edit_profile(data, checkpoint)
    # Validate every forms scaffold before target search can break at a cell.
    # A hidden/active tail or another sheet must not escape the preserving gate.
    forms_seen = set()
    for tree in book.xml.values():
        if tree.tag == q(O,'forms'): fail('unsupported_preserving_edit')
        for parent in tree.iter():
            tick(checkpoint)
            for node in parent:
                if node.tag == q(O,'forms'):
                    if parent not in book.sheets or parent in forms_seen or not _empty_forms(node):
                        fail('unsupported_preserving_edit')
                    forms_seen.add(parent)
    targets = [s for s in book.sheets if s.get(q(TB, 'name')) == spec['sheet']]
    if len(targets) != 1: fail('sheet_not_found')
    sheet = targets[0]; row_wanted, col_wanted = address(spec['cell'])
    if sheet.get(q(TB, 'protected'), 'false') != 'false': fail('protected_sheet')
    target = None
    for row, column, height, width, cell, parent in book.cells(sheet):
        if row <= row_wanted < row + height and column <= col_wanted < column + width:
            if height != 1 or width != 1: fail('repeated_target_cell')
            target = cell; break
    if target is None: fail('cell_not_found')
    if (target.tag != q(TB, 'table-cell') or target.get(q(TB, 'formula')) is not None
        or any(target.get(q(TB, n)) for n in ('number-columns-spanned', 'number-rows-spanned', 'protect'))
        or (target.get(q(TB, 'content-validation-name')) and rich_profile is None)):
        fail('unsupported_target_cell')
    old = book.value(target)
    if rich_profile is not None and old['type'] != 'float': fail('rich_numeric_edit_only')
    if old['type'] not in ('float', 'string', 'boolean'):
        fail('unsupported_target_type')
    if type(spec['expected']) is not type(old['value']) or spec['expected'] != old['value']:
        fail('cell_expected_mismatch')
    value = spec['value']
    clearing = allow_numeric_clear and format == 'ods' and old['type'] == 'float' and value is None
    if clearing:
        attrs = {}
        display = None
    elif old['type'] == 'float':
        decimal(value); attrs = {q(O, 'value-type'): 'float', q(O, 'value'): value}; display = value
    elif old['type'] == 'string':
        _literal(value); attrs = {q(O, 'value-type'): 'string'}; display = value
    else:
        if type(value) is not bool: fail('invalid_boolean_value')
        attrs = {q(O, 'value-type'): 'boolean', q(O, 'boolean-value'): str(value).lower()}; display = str(value).lower()
    if rich_profile is not None:
        _rich_edit_validation(book, rich_profile[0], sheet, target, row_wanted, col_wanted, value)
    # Keep style and identity; refuse arbitrary rich content rather than drop it.
    retained = {q(TB, 'content-validation-name')} if rich_profile is not None else set()
    allowed_values = ('value-type', 'value') if clearing else ('value-type', 'value', 'string-value', 'boolean-value')
    if set(target.attrib) - {q(O, k) for k in allowed_values} - {q(TB, 'style-name'), q(CALCEXT, 'value-type')} - retained:
        fail('unsupported_target_attributes')
    if any(child.tag != q(T, 'p') or child.attrib for child in target):
        fail('unsupported_target_content')
    literal_whitespace = any(len(child) for child in target)
    if literal_whitespace and (
            old['type'] != 'string' or len(target) != 1
            or any(q(O, name) in target.attrib for name in ('value', 'string-value', 'boolean-value'))
            or any(child.tag not in _LITERAL_WHITESPACE_TAGS for child in target[0])):
        fail('unsupported_target_content')
    if q(TB, 'style-name') in target.attrib: attrs[q(TB, 'style-name')] = target.get(q(TB, 'style-name'))
    for key in retained:
        if key in target.attrib: attrs[key] = target.get(key)
    if q(CALCEXT, 'value-type') in target.attrib:
        if target.get(q(CALCEXT, 'value-type')) != old['type']:
            fail('ambiguous_target_type')
        if not clearing:
            attrs[q(CALCEXT, 'value-type')] = old['type']
    root = book.xml['content.xml']; cells = [n for n in root.iter() if n.tag in (q(TB, 'table-cell'), q(TB, 'covered-table-cell'))]
    raw = book.parts['content.xml']; begin, end = _cell_span(raw, cells.index(target))
    content = _edited_cell_content(raw[begin:end], display, literal_whitespace=literal_whitespace)
    # Local namespace declarations make this independent of the source prefixes.
    attributes = ''.join(' ' + ('office:' if key.startswith('{'+O+'}') else 'calcext:' if key.startswith('{'+CALCEXT+'}') else 'table:') + key.split('}', 1)[1] + '="' + escape(text, {'"': '&quot;'}) + '"' for key, text in attrs.items())
    replacement = ('<table:table-cell xmlns:table="'+TB+'" xmlns:office="'+O+'" xmlns:text="'+T+'" xmlns:calcext="'+CALCEXT+'"'+attributes+'>').encode() + content + b'</table:table-cell>'
    changed_parts = {'content.xml': raw[:begin] + replacement + raw[end:]}
    if clearing:
        if rich_profile is not None:
            previous_count = rich_profile[1].counts()['nonempty_cells']
        else:
            previous_count = _existing_plain_calc_count(data, book, checkpoint)
        if previous_count is not None:
            changed_parts['meta.xml'] = _decrement_cell_count(book.parts['meta.xml'], previous_count, checkpoint)
    if format == 'fods':
        result = changed_parts['content.xml']
    else:
        result = _write_edit_archive(data, changed_parts, checkpoint)
    if 'meta.xml' in changed_parts and rich_profile is None:
        from tools.scoped_spreadsheet_conversion import ConversionRefused, inventory
        try:
            actual_count = inventory(result, 'ods', checkpoint=checkpoint).counts()['nonempty_cells']
        except ConversionRefused:
            # Keep the prior plain edit when the stock profile cannot represent
            # its blank, for example an empty inventory or a formula operand.
            del changed_parts['meta.xml']
            result = _write_edit_archive(data, changed_parts, checkpoint)
        else:
            if actual_count != previous_count - 1:
                fail('clear_cell_preservation_verification_failed')
    after = Spreadsheet(result, format, checkpoint=checkpoint)
    if len(result) > 1000000: fail('output_limit')
    found = [n for r, c, h, w, n, _ in after.cells(after.sheets[book.sheets.index(sheet)]) if r == row_wanted and c == col_wanted]
    if len(found) != 1: fail('edited_value_mismatch')
    written = after.value(found[0])
    if written['value'] != value: fail('edited_value_mismatch')
    if clearing:
        if written['type'] != 'blank' or found[0].attrib != attrs:
            fail('edited_value_mismatch')
        if tuple(after.parts) != tuple(book.parts) or any(
                after.parts[name] != changed_parts.get(name, book.parts[name]) for name in book.parts):
            fail('clear_cell_preservation_verification_failed')
    if rich_profile is not None:
        signature, actual = _rich_edit_profile(result, checkpoint)
        if signature != rich_profile[0]: fail('rich_preservation_verification_failed')
        def unchanged_cells(inventory):
            return [(name, r, c, cell) for name, cells in inventory.sheets for r, c, cell in cells
                    if (name, r, c) != (spec['sheet'], row_wanted, col_wanted)]
        if unchanged_cells(actual) != unchanged_cells(rich_profile[1]):
            fail('rich_preservation_verification_failed')
    return result
