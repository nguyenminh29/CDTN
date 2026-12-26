"""Search behavior and access intersection, isolated from application data."""
from unittest.mock import patch
import pytest
from sqlalchemy import Column, Integer, MetaData, String, Table, create_engine, insert, select
from app.modules.tickets import repository

@pytest.fixture
def search_db():
    metadata = MetaData()
    table = Table('search_tickets', metadata, Column('id', Integer, primary_key=True),
        Column('requester_id', Integer), Column('code', String), Column('title', String),
        Column('description', String), Column('solution', String), Column('ticket_status', String),
        Column('created_at', String), Column('resolved_at', String), Column('category_id', Integer))
    engine = create_engine('sqlite://')
    metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(insert(table), [dict(id=i, requester_id=owner, code=f'T{i}', title=title,
            description=description, solution=solution, ticket_status=status) for i,owner,title,description,solution,status in [
            (1, 10, 'Wi-Fi', 'Laptop offline', 'Reinstall driver', 'CLOSED'),
            (2, 20, 'Printer', 'Wi-Fi not connected', 'Reconnect device', 'RESOLVED'),
            (3, 10, 'Wi-Fi', '', 'Investigating', 'IN_PROGRESS'),
            (4, 10, 'Wi-Fi', '', '   ', 'CLOSED'),
            (5, 10, 'Literal 100%_fix', '', 'Restart', 'CLOSED'),
        ]])
        with patch.object(repository, 'tickets', table):
            yield connection, table
    engine.dispose()

def find(db, text='', owner=None):
    connection, table = db
    query = select(table.c.id)
    if owner is not None:
        query = query.where(repository.ticket_scope(owner, {'ticket.read_own'}))
    return connection.execute(repository.with_search(query, text, True).order_by(table.c.id)).scalars().all()

def test_only_resolved_with_nonblank_solution(search_db):
    assert find(search_db) == [1, 2, 5]

def test_matches_title_description_solution_and_code(search_db):
    assert find(search_db, 'Wi-Fi') == [1, 2]
    assert find(search_db, 'driver') == [1]
    assert find(search_db, 'T2') == [2]
    assert find(search_db, '  driver  ') == [1]

def test_search_keeps_access_scope(search_db):
    assert find(search_db, 'Wi-Fi', owner=10) == [1]
    assert find(search_db, 'Wi-Fi', owner=99) == []

def test_wildcards_and_sql_input_are_literal(search_db):
    assert find(search_db, '%_') == [5]
    assert find(search_db, "' OR 1=1 --") == []

def test_filter_can_be_disabled_for_existing_lists(search_db):
    connection, table = search_db
    query = repository.with_search(select(table.c.id), '', False)
    assert len(connection.execute(query).all()) == 5


def test_team_history_reads_other_owners_but_only_safe_fields(search_db):
    from app.modules.tickets.queries import resolved_team_history
    from app.modules.identity.authorization import Principal, PERMISSIONS
    c, _ = search_db
    p = Principal(99, 'tech@example.test', frozenset({'TECHNICIAN'}), frozenset(PERMISSIONS['TECHNICIAN']))
    result = resolved_team_history(c, p, 'Wi-Fi')
    assert result['total'] == 2
    assert {row['id'] for row in result['items']} == {1, 2}
    assert all(set(row) == {'id', 'code', 'title', 'description', 'solution', 'ticket_status', 'resolved_at'} for row in result['items'])
    assert 'ticket.read_dept' not in p.permissions
    assert 'ticket.supplement_dept' not in p.permissions
    assert 'dispatch.override' not in p.permissions


def test_team_history_requires_explicit_permission(search_db):
    from app.modules.tickets.queries import resolved_team_history
    from app.modules.identity.authorization import Principal
    from app.shared.errors import DomainError
    c, _ = search_db
    p = Principal(10, 'requester@example.test', frozenset({'REQUESTER'}), frozenset({'ticket.read_own'}))
    with pytest.raises(DomainError):
        resolved_team_history(c, p)


def test_team_history_pagination_and_literal_search(search_db):
    from app.modules.tickets.queries import resolved_team_history
    from app.modules.identity.authorization import Principal
    c, _ = search_db
    p = Principal(99, '', frozenset(), frozenset({'ticket.search_resolved_team'}))
    result = resolved_team_history(c, p, page=2, page_size=2)
    assert result['total'] == 3 and len(result['items']) == 1
    assert resolved_team_history(c, p, '%_')['items'][0]['id'] == 5


def test_similarity_excludes_source_and_open_and_blank_solutions(search_db):
    from app.modules.tickets.queries import similar_resolved
    from app.modules.identity.authorization import Principal
    c, _ = search_db
    p = Principal(10, '', frozenset(), frozenset({'ticket.search_resolved_team', 'ticket.read_own'}))
    result = similar_resolved(c, p, 1)
    assert [row['id'] for row in result['items']] == [2]
    assert result['method'] == 'issue_family_whole_tokens_v2'


def test_similarity_cannot_read_unassigned_source(search_db):
    from app.modules.tickets.queries import similar_resolved
    from app.modules.identity.authorization import Principal
    from app.shared.errors import DomainError
    c, _ = search_db
    p = Principal(99, '', frozenset(), frozenset({'ticket.search_resolved_team', 'ticket.read_own'}))
    with pytest.raises(DomainError) as error:
        similar_resolved(c, p, 1)
    assert error.value.status == 404


def test_similarity_permission_and_no_generic_fallback(search_db):
    from app.modules.tickets.queries import similar_resolved
    from app.modules.identity.authorization import Principal
    from app.modules.tickets.similarity import keywords
    from app.shared.errors import DomainError
    c, _ = search_db
    with pytest.raises(DomainError) as error:
        similar_resolved(c, Principal(10, '', frozenset(), frozenset({'ticket.read_own'})), 1)
    assert error.value.status == 403
    assert keywords('Tôi cần hỗ trợ', 'máy bị lỗi không kết nối được') == ()
    assert keywords('Wi-Fi không kết nối', '') == ('wifi',)
    assert len(keywords(' '.join(f'term{i}' for i in range(50)), '')) == 16
    assert repository.similar_resolved_rows(c, 1, (), 5) == []


def test_similarity_orders_title_matches_first_and_limits(search_db):
    c, table = search_db
    c.execute(insert(table), [dict(id=6, requester_id=20, code='T6', title='WiFi', description='',
                                 solution='Check AP', ticket_status='CLOSED')])
    rows = repository.similar_resolved_rows(c, 1, ('wifi',), 1)
    assert [row['id'] for row in rows] == [6]
    assert set(rows[0]) == {'id', 'code', 'title', 'description', 'solution', 'ticket_status', 'resolved_at'}


def test_whole_words_do_not_match_printer_in_computer():
    from app.modules.tickets.similarity import relevance, keywords
    source = {'title': 'Máy in kẹt giấy', 'description': ''}
    assert relevance(source, {'title': 'Máy tính lỗi Wi-Fi', 'description': ''}) is None
    assert 'paperjam' in keywords('Máy in kẹt giấy', '')
    assert relevance(source, {'title': 'Máy in in mờ', 'description': ''}) is None
    assert relevance(source, {'title': 'Máy in kẹt giấy ở bộ kéo', 'description': ''}) is not None


def test_family_filter_generic_noise_and_wifi_spelling():
    from app.modules.tickets.similarity import relevance
    source = {'title': '[DEMO] Wi-Fi văn phòng', 'description': 'Kiểm tra giúp tôi'}
    assert relevance(source, {'title': 'Máy in văn phòng', 'description': 'Kiểm tra giúp tôi'}) is None
    assert relevance(source, {'title': 'Wifi mất mạng', 'description': ''}) is not None
    assert relevance(source, {'title': 'Wi Fi chập chờn', 'description': ''}) is not None
    assert relevance({'title': 'Kiểm tra giúp tôi', 'description': ''}, source) is None


def test_same_category_priority_and_no_category_override_of_bad_match():
    from app.modules.tickets.similarity import relevance
    source = {'title': 'Wifi', 'description': '', 'category_id': 1}
    good = {'title': 'Wi-Fi', 'description': '', 'category_id': 1}
    other_category = {**good, 'category_id': 2}
    assert relevance(source, good) > relevance(source, other_category)
    assert relevance(source, {'title': 'Máy in', 'description': '', 'category_id': 1}) is None


@pytest.mark.parametrize('label,title', [
    ('Cổng Ethernet / mạng LAN', 'Cổng Ethernet bị hỏng'),
    ('VPN công ty', 'VPN không đăng nhập được'),
    ('DNS / phân giải tên', 'Lỗi phân giải tên miền DNS'),
    ('Internet / proxy', 'Proxy không truy cập Internet'),
    ('Máy tính / thiết bị ngoại vi', 'Bàn phím laptop bị hỏng'),
    ('Máy in', 'Máy in bị kẹt giấy'),
    ('Windows / driver', 'Windows bị màn hình xanh'),
    ('Ứng dụng / phần mềm', 'Excel không mở bảng tính'),
    ('Tài khoản / đăng nhập', 'Tài khoản bị khóa, quên mật khẩu'),
    ('Quyền truy cập', 'Không có quyền truy cập thư mục'),
    ('Email / Outlook', 'Outlook không gửi được thư'),
    ('Teams / lịch họp', 'Teams không tham gia cuộc họp'),
    ('Wi-Fi', 'Laptop không kết nối Wi Fi'),
])
def test_all_service_choices_have_relevant_matches(label, title):
    from app.modules.tickets.service_filter import ServiceFilter, matches_service
    assert matches_service(title, '', ServiceFilter(label))


def test_service_whole_words_aliases_and_generic_exclusions():
    from app.modules.tickets.service_filter import ServiceFilter as S, matches_service as match
    assert match('Outlook lỗi', '', S.EMAIL)
    assert match('WiFi mất kết nối', '', S.WIFI)
    assert match('Wi-Fi mất kết nối', '', S.WIFI)
    assert not match('Máy tính lỗi Wifi', '', S.PRINTER)
    assert not match('Máy tính lỗi Wifi', '', S.HARDWARE)
    assert not match('Lập kế hoạch planting', '', S.LAN)
    assert not match('Excel không mở tệp', '', S.EMAIL)
    assert not match('Outlook có lỗi', '', S.SOFTWARE)


def test_service_filter_before_pagination_and_keeps_scope(search_db):
    from app.modules.tickets.service_filter import ServiceFilter as S
    from app.modules.tickets.queries import resolved_team_history
    from app.modules.identity.authorization import Principal
    c, table = search_db
    p = Principal(99, '', frozenset(), frozenset({'ticket.search_resolved_team'}))
    all_matches = resolved_team_history(c, p, service=S.WIFI)
    assert all_matches['total'] == 2
    assert len(resolved_team_history(c, p, page=2, page_size=1, service=S.WIFI)['items']) == 1
    assert resolved_team_history(c, p, q='driver', service=S.WIFI)['total'] == 1
    query = repository.with_search(select(table), '', True).where(repository.ticket_scope(10, {'ticket.read_own'}))
    total, rows = repository.service_filtered_page(c, query, S.WIFI, 1, 10)
    assert total == 1 and rows[0]['id'] == 1
