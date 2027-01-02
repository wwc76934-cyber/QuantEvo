import pytest

from quantevo.p05p.precheck import check_interval


@pytest.mark.parametrize('expr,interval', [
    ('rank(mean(hfq_open/lag(hfq_close,1)-1,8))', 'overnight'),
    ('log(lag(hfq_open,3))-log(lag(hfq_close,4))', 'overnight'),
    ('std(hfq_close/hfq_open-1,6)', 'intraday'),
    ('ret(hfq_close,1)', 'close_to_close'),
])
def test_relative_dates(expr, interval):
    assert check_interval(expr, interval)['comparisons'] == 1


@pytest.mark.parametrize('expr,interval', [
    ('hfq_open/hfq_close-1', 'overnight'),
    ('ret(hfq_open,1)-ret(hfq_close,1)', 'overnight'),
    ('hfq_close/lag(hfq_open,1)', 'intraday'),
    ('ret(hfq_close,3)', 'close_to_close'),
    ('hfq_open/lag(hfq_close,1)+hfq_open/hfq_close', 'overnight'),
])
def test_no_cross_clock(expr, interval):
    with pytest.raises(ValueError, match='relative lag'):
        check_interval(expr, interval)


def test_rolling_vs_elementwise():
    with pytest.raises(ValueError, match='two series'):
        check_interval('min(hfq_high,hfq_low)', 'intraday')


def test_archived_costs_and_interruption():
    from quantevo.p05p import OUT, DESIGN, read
    summary = read(OUT/'summary.json')
    phases = read(OUT/'analysis.json')['phases'].values()
    total = sum(x['micro'] for x in phases)
    assert total == sum(2*x['inputs']+8*(x['visible']+x['reasoning']) for x in phases)
    assert total == summary['micro'] <= 6_500_000
    assert DESIGN['prior'] + total == summary['cumulative_micro'] <= 23_480_000
    assert summary['tickets'] == sum(x['calls'] for x in phases)
    for path in OUT.glob('runs/*/interrupted.json'):
        ticket = read(path)
        row = summary['cases'][path.parent.name]
        assert ticket['micro'] > ticket['reserved_micro']
        assert ticket['micro'] == 2*ticket['inputs']+8*ticket['outputs']
        assert not row['submitted'] and not row['valid']


def test_archive_keeps_reference_separate():
    from quantevo.p05p import OUT, read, digest
    for path in OUT.glob('runs/*/audit.json'):
        record = read(path)
        row = record['summary']
        for item in record['experiments']:
            assert digest(path.parent/(item['experiment']+'.py')) == item['code']
        if row['valid_complete']:
            assert all(row['checks'].values()) and row['draft_approved']
        if row['checks']['engineering']:
            ref = read(path.parent/'replication.json')['formula_reference']
            if not ref:
                assert not row['checks']['formula'] and not row['valid_complete']
