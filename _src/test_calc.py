#!/usr/bin/env python3
"""EasyCalc 계산 공식 자동 검산 / formula tests.

사용법: python3 _src/test_calc.py   (build.py가 빌드 전에 자동 실행)
- calc.html 안의 실제 계산 함수(JS)를 node로 실행하고,
  파이썬(Decimal)으로 따로 만든 공식 결과와 원 단위까지 비교합니다.
- 요율·간이세액표를 바꾸면 아래 '고정 검산값'도 공식 자료로 다시 확인해서 고치세요.
종료 코드: 0 통과 / 1 실패 / 2 node 없음(건너뜀)
"""
import json, os, re, shutil, subprocess, sys
from datetime import date, timedelta
from decimal import Decimal as Dc, ROUND_FLOOR, ROUND_HALF_UP

SRC = os.path.dirname(os.path.abspath(__file__))
calc = open(os.path.join(SRC, 'calc.html'), encoding='utf-8').read()
yearend = open(os.path.join(SRC, 'yearend.html'), encoding='utf-8').read()

# ---------- 고정 검산값 (공식 자료로 직접 확인한 값) ----------
# 연봉 5,000만, 본인 1명, 자녀 0, 식대 20만, 퇴직금 별도, 원천징수 100% (간이세액표 2026.3.1 시행판)
GOLDEN_SALARY = [((50_000_000, 200_000, 1, 0, 0, 100), {'itax': 190_620, 'ltax': 19_060, 'net': 3_556_607})]
# 홈 첫 화면 영수증 예시값 (build.py에 한 줄로 적힌 HOME_SAMPLE을 읽음)
_b = open(os.path.join(SRC, 'build.py'), encoding='utf-8').read()
HOME_SAMPLE, HOME_SAMPLE_FW = (json.loads(re.search(rf'^{n} = (\{{.*\}})$', _b, re.M).group(1)) for n in ('HOME_SAMPLE', 'HOME_SAMPLE_FW'))
# 4대보험 근로자 요율 (2027.1~): 국민연금 5%(기준소득월액 41만~659만, 2027.6까지), 건강 3.595%, 장기요양 13.90%, 고용 1%
PENSION, P_LO, P_HI, HEALTH, CARE, EMP = Dc('0.05'), 410_000, 6_590_000, Dc('0.03595'), Dc('0.1390'), Dc('0.010')


# ---------- calc.html에서 함수 꺼내기 ----------
def js_function(name, calc=calc):
    i = calc.index(f'function {name}(')
    j = calc.index('{', i)
    depth = 0
    for k in range(j, len(calc)):
        depth += {'{': 1, '}': -1}.get(calc[k], 0)
        if depth == 0:
            return calc[i:k + 1]
    raise ValueError(name)


def js_const(name):
    m = re.search(rf'^const {name}=.*$', calc, re.M)
    if not m:
        raise ValueError(name)
    return m.group(0)


wh = re.search(r'^window\.WH_TABLE=.*$', calc, re.M).group(0)
JS = 'const window={};' + wh + '\n' + '\n'.join(
    [js_const(n) for n in ['won', 'fl10', 'pad', 'D', 'addM', 'fullMonths', 'leaveDays']] +
    [js_function(n) for n in ['whBase', 'withholding', 'netPay', 'schedule', 'savCalc', 'severance', 'invCalc', 'inflCalc', 'raiseCalc', 'monthHours', 'otPay', 'reading']] +
    [re.search(r'^const YE=.*$', yearend, re.M).group(0)] + [js_function(n, yearend) for n in ['yeWageDed', 'yeTax', 'yeEarned', 'yeCard', 'yeCalc']]) + r'''
const lang='ko';
const C=JSON.parse(require('fs').readFileSync(0,'utf8')),R={};
R.mh=C.mh.map(monthHours);R.ot=C.ot.map(a=>otPay(...a));
R.ye=C.ye.map(yeCalc);{const z={cc:0,dc:0,mk:0,tr:0,cu:0};R.yecard=[yeCard(5e7,0,{...z,cc:1.3e7,dc:3e6}),yeCard(5e7,0,{...z,dc:2.5e7,mk:3e6,tr:1e6})];R.yehome=yeCalc({...C.ye[0],home:2e5}).homeC}
R.salary=C.salary.map(a=>netPay(...a));
R.loan=C.loan.map(a=>{const s=schedule(...a);return{ti:s.ti,total:s.total,first:s.rows[0][1],last:s.rows[s.rows.length-1][1],bal:s.rows[s.rows.length-1][4]}});
R.saving=C.saving.map(a=>savCalc(...a));
R.sev=C.sev.map(([s,e,p,b,l])=>severance(D(s),D(e),p,b,l));
R.leave=C.leave.map(([s,b])=>{const m=fullMonths(D(s),D(b)),y=Math.floor(m/12);return y<1?Math.min(11,m):leaveDays(y)});
R.invest=C.invest.map(a=>invCalc(...a));R.infl=C.infl.map(a=>inflCalc(...a));
R.raise=C.raise.map(a=>{const r=raiseCalc(...a);r.chk=netPay(r.newPay,a[2],a[3],a[4],0,100).net-netPay(a[0],a[2],a[3],a[4],0,100).net;return r});
R.read=C.sev.map((a,i)=>R.sev[i].amount).concat([0.4,9999.5,10000,1e8-0.4,123456789.5]).map(v=>[v,won(v),reading(v)]);
process.stdout.write(JSON.stringify(R));'''


# ---------- 파이썬으로 따로 만든 공식 ----------
def fl10(x):
    return int((Dc(x) / 10).to_integral_value(ROUND_FLOOR)) * 10


def py_insurance(annual, free, sev, off=''):
    # 보험료는 원 단위 과세 급여(원 미만 버림)에 요율을 곱함 (실제 급여 계산과 같게)
    monthly = Dc(annual) / (13 if sev else 12)
    taxable = Dc(int(max(Dc(0), monthly - free)))
    base = min(P_HI, max(P_LO, int(taxable // 1000) * 1000))
    pension = fl10(base * PENSION) if taxable else 0
    health = fl10(taxable * HEALTH)
    care = fl10(health * CARE)
    emp = fl10(taxable * EMP)
    return monthly, 0 if 'p' in off else pension, health, 0 if 'c' in off else care, 0 if 'e' in off else emp


def py_loan(P, rate, n, m):
    r = Dc(str(rate)) / 100 / 12
    half = lambda x: int(Dc(x).quantize(Dc(1), ROUND_HALF_UP))
    pmt = Dc(P) / n if r == 0 else Dc(P) * r * (1 + r) ** n / ((1 + r) ** n - 1)
    bal, ti, rows = P, 0, []
    for i in range(1, n + 1):
        it = half(bal * r)
        if i == n:
            pr = bal
        elif m == 'annuity':
            pr = min(bal, half(pmt) - it)
        elif m == 'principal':
            pr = half(Dc(P) / n)
        else:
            pr = 0
        bal -= pr; ti += it; rows.append((pr + it, max(0, bal)))
    return {'ti': ti, 'total': P + ti, 'first': rows[0][0], 'last': rows[-1][0], 'bal': rows[-1][1]}


def py_saving(kind, amt, rate, n, comp, tax):
    i = Dc(str(rate)) / 1200
    principal = amt * n if kind == 'saving' else amt
    if kind == 'deposit':
        g = amt * ((1 + i) ** n - 1) if comp == 'compound' else amt * i * n
    else:
        g = (amt * ((1 + i) ** n - 1) / i * (1 + i) - principal if i else 0) if comp == 'compound' else amt * i * n * (n + 1) / 2
    g = int(Dc(g).to_integral_value(ROUND_FLOOR))
    t = int((Dc(g) * Dc(str(tax)) / 100).to_integral_value(ROUND_FLOOR))
    return {'principal': principal, 'gross': g, 'tax': t, 'net': g - t, 'maturity': principal + g - t}


def add_months(d, n):
    y, m = divmod(d.month - 1 + n, 12)
    y += d.year; m += 1
    last = (date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)).day
    return date(y, m, min(d.day, last))


def py_sev(s, e, pay, bonus, lpay):
    S, E = date.fromisoformat(s), date.fromisoformat(e)
    R = E + timedelta(days=1)
    days = (R - S).days
    pdays = (R - add_months(R, -3)).days
    wages = Dc(pay) * 3 + Dc(bonus) * 3 / 12 + Dc(lpay) * 3 / 12
    avg = wages / pdays
    return {'days': days, 'pDays': pdays, 'avg': avg, 'eligible': add_months(S, 12) <= R, 'amount': avg * 30 * days / 365}


def py_leave(s, b):
    S, B = date.fromisoformat(s), date.fromisoformat(b)
    m = 0
    while add_months(S, m + 1) <= B:
        m += 1
    y = m // 12
    return min(11, m) if y < 1 else min(25, 15 + (y - 1) // 2)  # 근로기준법 제60조


def py_invest(init, mon, rate, n, comp):
    R = Dc(str(rate)) / 100
    i = (1 + R) ** (Dc(1) / 12) - 1 if comp == 'y' else R / 12
    pw = (1 + i) ** n
    value = init * pw + (mon * (pw - 1) / i * (1 + i) if i else Dc(mon) * n)
    principal = init + mon * n
    return {'principal': principal, 'value': value, 'gain': value - principal}


def py_infl(amt, rate, yrs):
    f = (1 + Dc(str(rate)) / 100) ** yrs
    return {'future': amt * f, 'value': amt / f, 'loss': 1 - 1 / f}


# ---------- 연말정산 (2026년 귀속): 법령 구간표를 따로 적어 다시 계산 ----------
def bracket(x, table):
    """[(구간 시작, 세율%)] 누적 방식 (JS는 누진공제 방식이라 서로 다른 길로 검산)"""
    total = Dc(0)
    for (lo, r), nxt in zip(table, table[1:] + [(None, 0)]):
        if x > lo:
            total += (min(x, nxt[0]) if nxt[0] else x) * Dc(r) / 100 - Dc(lo) * r / 100
    return total


MAN = 10_000
WAGE = [(0, 70), (500 * MAN, 40), (1500 * MAN, 15), (4500 * MAN, 5), (10000 * MAN, 2)]
RATE = [(0, 6), (1400 * MAN, 15), (5000 * MAN, 24), (8800 * MAN, 35), (15000 * MAN, 38), (30000 * MAN, 40), (50000 * MAN, 42), (100000 * MAN, 45)]
YE0 = dict(pay=50_000_000, free=200_000, mon=12, ratio=100, wh=None, mlim=8_000_000, ed1n=1, ed2n=1, **dict.fromkeys(
    'cc dc mk tr cu ps irp ins md1 md2 ed0 ed1 ed2 rent sub jeon mort home dn1 dn2 pol kid kid9 etc old dis birth sp wed'.split(), 0))


def fl(x):
    return int(Dc(x).to_integral_value(ROUND_FLOOR))


def py_ye(i):
    i = type('I', (), i)
    g = max(0, i.pay - i.free * 12) * i.mon // 12
    m = g // i.mon
    income = g - min(2000 * MAN, fl(bracket(g, WAGE)))
    months = range(13 - i.mon, 13)
    pension = sum(fl10(min(659 * MAN if k >= 7 else 637 * MAN, max(41 * MAN if k >= 7 else 40 * MAN, m // 1000 * 1000)) * Dc('0.0475')) for k in months) if m else 0
    health = fl10(m * Dc('0.03595'))
    social = (health + fl10(health * Dc('0.1314')) + fl10(m * Dc('0.009'))) * i.mon
    person = 150 * MAN * (1 + i.sp + i.kid + i.etc) + 100 * MAN * i.old + 200 * MAN * i.dis
    # 카드: 25% 문턱을 공제율 낮은 것부터 채움
    low, left, raw, groups = g <= 7000 * MAN, Dc(g) / 4, Dc(0), []
    groups = [(i.cc + (0 if low else i.cu), 15), (i.dc + (i.cu if low else 0), 30), (i.mk + i.tr, 40)]
    for amt, r in groups:
        use = min(left, amt); left -= use; raw += (Dc(amt) - use) * r / 100
    lim = ((300, 350, 400) if low else (250, 275, 300))[min(2, i.kid)] * MAN
    bonus = Dc(i.mk + i.tr) * 40 / 100 + (Dc(i.cu) * 30 / 100 if low else 0)
    card = fl(raw if raw <= lim else lim + min(raw - lim, bonus, (300 if low else 200) * MAN))
    sub = fl(Dc(min(i.sub, 300 * MAN)) * 40 / 100) if low else 0
    jeon = min(fl(Dc(i.jeon) * 40 / 100), 400 * MAN - sub)
    mort = min(i.mort, i.mlim - sub - jeon)
    rich = g > 5500 * MAN
    pen = fl(Dc(min(900 * MAN, min(600 * MAN, i.ps) + i.irp)) * (12 if rich else 15) / 100)
    n9 = min(i.kid, i.kid9)
    kid = [0, 25, 55][min(2, n9)] * MAN + max(0, n9 - 2) * 40 * MAN + [0, 30, 50, 70][i.birth] * MAN
    th = Dc(g) * 3 / 100
    med = max(Dc(0), i.md2 - th)
    med = min(Dc(700 * MAN), med) + max(Dc(0), i.md1 - max(Dc(0), th - i.md2))
    edu = i.ed0 + min(i.ed1, 300 * MAN * i.ed1n) + min(i.ed2, 900 * MAN * i.ed2n)
    dlim = Dc(income) / 10 + min(Dc(income) / 5, i.dn1) if i.dn2 else Dc(income) * 3 / 10
    dn = min(dlim, i.dn1 + i.dn2)
    rent = 0 if g > 8000 * MAN else fl(Dc(min(i.rent, 1000 * MAN)) * (15 if rich else 17) / 100)
    items = fl(Dc(min(i.ins, 100 * MAN)) * 12 / 100) + fl(med * 15 / 100) + fl(Dc(edu) * 15 / 100) + fl(bracket(dn, [(0, 15), (1000 * MAN, 30)])) + rent

    def ten(x):  # 10만 원까지 100/110
        return Dc(min(x, 10 * MAN)) * 100 / 110
    hm = min(i.home, 2000 * MAN)
    home = fl(ten(hm) + max(0, min(hm, 20 * MAN) - 10 * MAN) * Dc('0.4') + max(0, hm - 20 * MAN) * Dc('0.15'))
    po = min(i.pol, income)
    pol = fl(ten(po) + max(0, min(po, 3000 * MAN) - 10 * MAN) * Dc('0.15') + max(0, po - 3000 * MAN) * Dc('0.25'))
    res = []
    for house, ins, special in ((jeon + mort, social, items), (0, 0, 13 * MAN)):
        cut = min(2500 * MAN, house + sub + card)
        tax = fl(bracket(max(0, income - person - pension - ins - cut), RATE))
        c = Dc(tax) * 55 / 100 if tax <= 130 * MAN else Dc('715000') + (tax - 130 * MAN) * Dc('0.3')
        if g <= 3300 * MAN: cap = Dc(74 * MAN)
        elif g <= 7000 * MAN: cap = max(Dc(66 * MAN), 74 * MAN - (g - 3300 * MAN) * Dc('0.008'))
        elif g <= 12000 * MAN: cap = max(Dc(50 * MAN), 66 * MAN - Dc(g - 7000 * MAN) / 2)
        else: cap = max(Dc(20 * MAN), 50 * MAN - Dc(g - 12000 * MAN) / 2)
        res.append(fl10(max(0, tax - fl(min(c, cap)) - kid - (50 * MAN if i.wed else 0) - pen - home - pol - special)))
    final = min(res)
    return {'gross': g, 'income': income, 'pension': pension, 'final': final, 'local': fl10(Dc(final) / 10)}


import random
_rnd = random.Random(2026)


def _ye_random():
    i = dict(YE0, pay=_rnd.choice([1800, 3000, 4200, 5800, 7230, 8230, 9000, 12500, 20000, 45000]) * MAN + _rnd.randrange(0, 9999), mon=_rnd.choice([12, 12, 12, 7, 3]),
             free=_rnd.choice([0, 200_000]), kid=_rnd.randrange(4), kid9=_rnd.randrange(4), sp=_rnd.randrange(2), etc=_rnd.randrange(2), old=_rnd.randrange(2),
             dis=_rnd.randrange(2) * _rnd.randrange(2), wed=_rnd.randrange(2), birth=_rnd.randrange(4), mlim=_rnd.choice([6, 8, 18, 20]) * 1_000_000,
             ed1n=_rnd.randrange(1, 3), ed2n=_rnd.randrange(1, 3))
    for k in 'cc dc mk tr cu ps irp ins md1 md2 ed0 ed1 ed2 rent sub jeon mort home dn1 dn2 pol'.split():
        if _rnd.random() < .4:
            i[k] = int(10 ** _rnd.uniform(4, 7.6))
    return i


# ---------- 검산 조합 ----------
CASES = {
    'ye': [YE0] + [_ye_random() for _ in range(300)],
    'ot': [[10_700, 1, 0, 0, 0, True], [10_700, 0, 1, 0, 0, True], [10_700, 40, 20, 16, 4, True], [10_700, 40, 20, 16, 4, False], [12_345, 10.5, 3, 8, 0, True]],
    'mh': [40, 20, 15, 14, 0, 52, 35],
    'salary': [list(a) for a, _ in GOLDEN_SALARY] + [[a, f, fam, k, sv, w] for a in (24_000_000, 36_000_000, 50_000_000, 72_000_000, 100_000_000, 150_000_000, 300_000_000)
                                                     for f, fam, k, sv, w in ((200_000, 1, 0, 0, 100), (0, 3, 1, 1, 80), (200_000, 4, 2, 0, 120))]
              + [[a, f, 1, 0, 0, 100, off] for a, f in ((26_836_000, 0), (36_000_000, 200_000)) for off in ('p', 'c', 'e', 'pce')]
              + [HOME_SAMPLE_FW['args'], HOME_SAMPLE['args']],
    'loan': [[P, r, n, m] for P, r, n in ((300_000_000, 4.2, 360), (10_000_000, 5.5, 12), (50_000_000, 0, 60), (123_456_789, 3.85, 240))
             for m in ('annuity', 'principal', 'bullet')],
    'saving': [[k, a, r, n, c, t] for k, a in (('deposit', 10_000_000), ('saving', 500_000)) for r, n in ((3.5, 12), (4.1, 36), (0, 12))
               for c in ('simple', 'compound') for t in (15.4, 0)],
    'sev': [['2021-03-02', '2026-10-18', 3_500_000, 3_000_000, 0], ['2025-11-01', '2026-10-31', 2_500_000, 0, 0],
            ['2025-11-01', '2026-10-30', 2_500_000, 0, 0], ['2016-01-01', '2026-02-28', 5_000_000, 6_000_000, 400_000]],
    'invest': [[i0, m, r, n, c] for i0, m in ((10_000_000, 500_000), (0, 300_000), (50_000_000, 0)) for r, n in ((7, 240), (4.5, 120), (0, 60))
               for c in ('m', 'y')],
    'infl': [[a, r, y] for a in (1_000_000, 123_456_789) for r, y in ((2, 10), (3.5, 30), (0, 5), (10, 1))],
    'raise': [[p, pct, f, fam, k] for p in (30_000_000, 50_000_000, 100_000_000) for pct, f, fam, k in ((5, 200_000, 1, 0), (3, 0, 3, 1), (10, 200_000, 4, 2))],
    'leave': [['2023-03-02', '2026-10-18'], ['2026-01-15', '2026-10-18'], ['2025-10-18', '2026-10-18'], ['2025-10-19', '2026-10-18'],
              ['2024-10-18', '2026-10-18'], ['2003-05-01', '2026-10-18'], ['2024-01-31', '2024-02-29']],
}


def main():
    if not shutil.which('node'):
        print('test_calc: node 없음 → 건너뜀')
        return 2
    # 임시 파일 없이 표준입력으로 node에 전달
    p = subprocess.run(['node', '-'], input=JS.replace('JSON.parse(require(\'fs\').readFileSync(0,\'utf8\'))', json.dumps(CASES)), capture_output=True, text=True)
    if p.returncode:
        print(p.stderr); return 1
    R = json.loads(p.stdout)
    fails, n = [], 0

    def check(label, got, want, tol=0):
        nonlocal n
        n += 1
        if (abs(float(got) - float(want)) > tol) if tol else (got != want):
            fails.append(f'{label}: JS={got} / 기대값={want}')

    # 시급 → 월급: 주 40시간 = 209시간, 15시간 미만은 주휴 없음, 40시간 초과는 40시간까지
    for a, r in zip(CASES['mh'], R['mh']):
        h = min(40, a)
        hol = Dc(h) / 5 if h >= 15 else Dc(0)
        check(f'월 유급시간 주{a}시간', r['hours'], int(((h + hol) * 365 / 7 / 12).quantize(Dc(1), ROUND_HALF_UP)))
        check(f'주휴 비율 주{a}시간', r['share'], hol / (h + hol) if h else 0, 1e-12)
    # 연장·야간·휴일수당 (근로기준법 제56조)
    for a, r in zip(CASES['ot'], R['ot']):
        rate, k = Dc(a[0]), ((3, 1, 3, 4) if a[5] else (2, 0, 2, 2))  # 배수 × 2
        p = [int((rate * Dc(str(h)) * m / 2).quantize(Dc(1), ROUND_HALF_UP)) for h, m in zip(a[1:5], k)]
        check(f'수당 {a}', [r['ot'], r['nt'], r['hd']], [p[0], p[1], p[2] + p[3]])
    check('주 40시간 = 209시간', R['mh'][0]['hours'], 209)
    check('최저임금 월급', 10_700 * R['mh'][0]['hours'], HOME_SAMPLE_FW['monthly'])
    for (a, want) in GOLDEN_SALARY:
        r = R['salary'][0]
        for k, v in want.items():
            check(f'연봉 고정값 {a} {k}', round(r[k]), v)
    # 홈 첫 화면 영수증 숫자(build.py HOME_SAMPLE)가 실제 계산 결과와 같은지
    for r, smp in ((R['salary'][-1], HOME_SAMPLE), (R['salary'][-2], HOME_SAMPLE_FW)):
        for k, v in smp.items():
            if k != 'args':
                check(f'홈 영수증 {k}', round(r[k]), v)
    for a, r in zip(CASES['salary'], R['salary']):
        monthly, pension, health, care, emp = py_insurance(a[0], a[1], a[4], a[6] if len(a) > 6 else '')
        check(f'연봉 {a} 국민연금', r['pension'], pension); check(f'연봉 {a} 건강', r['health'], health)
        check(f'연봉 {a} 장기요양', r['care'], care); check(f'연봉 {a} 고용', r['emp'], emp)
        check(f'연봉 {a} 지방소득세', r['ltax'], fl10(r['itax'] * Dc('0.1')))
        check(f'연봉 {a} 실수령 합계', r['net'], float(monthly) - (pension + health + care + emp + r['itax'] + r['ltax']), 1e-6)
        check(f'연봉 {a} 소득세 10원 단위', r['itax'] % 10, 0)
    # 소득세는 월급이 오르면 줄지 않고, 가족이 늘면 늘지 않아야 함
    it = [r['itax'] for a, r in list(zip(CASES['salary'], R['salary']))[len(GOLDEN_SALARY):-2] if a[1:] == [200_000, 1, 0, 0, 100]]
    check('소득세 단조 증가(연봉↑)', it == sorted(it), True)
    for a, r in zip(CASES['loan'], R['loan']):
        w = py_loan(*a)
        for k in w:
            check(f'대출 {a} {k}', r[k], w[k])
    for a, r in zip(CASES['saving'], R['saving']):
        w = py_saving(*a)
        for k in w:
            check(f'예적금 {a} {k}', r[k], w[k])
    for a, r in zip(CASES['sev'], R['sev']):
        w = py_sev(*a)
        check(f'퇴직금 {a} 재직일수', r['days'], w['days']); check(f'퇴직금 {a} 3개월 일수', r['pDays'], w['pDays'])
        check(f'퇴직금 {a} 지급 대상', r['eligible'], w['eligible'])
        check(f'퇴직금 {a} 금액', r['amount'], w['amount'], 1e-4)
    # 큰 숫자(won)와 한글 표기(reading)가 같은 금액인지
    for v, big, kr in R['read']:
        m = re.match(r'(?:([\d,]+)억)? ?(?:([\d,]+)만)? ?([\d,]+)? 원$', kr)
        got = sum(int((g or '0').replace(',', '')) * u for g, u in zip(m.groups(), (10**8, 10**4, 1))) if m else 0
        check(f'금액 표기 {v}', got, int(big.replace(',', '')))
    for a, r in zip(CASES['ye'], R['ye']):
        w = py_ye(a)
        for k in w:
            check(f'연말정산 {k} { {x: y for x, y in a.items() if y} }', r[k], w[k])
    # 손으로 확인한 카드 공제 예시: 총급여 5천만, 신용 1,300만·체크 300만 → 97.5만 / 체크 2,500만·시장 300만·교통 100만 → 460만
    check('카드 공제 예시 1', R['yecard'][0]['ded'], 975_000); check('카드 공제 예시 2', R['yecard'][1]['ded'], 4_600_000)
    check('고향사랑기부 20만 원', R['yehome'], 130_909)  # 지방소득세 포함 약 14.4만
    for a, r in zip(CASES['leave'], R['leave']):
        check(f'연차 {a}', r, py_leave(*a))

    for a, r in zip(CASES['invest'], R['invest']):
        w = py_invest(*a)
        for k in w:
            check(f'복리투자 {a} {k}', r[k], w[k], max(1e-6, abs(float(w[k])) * 1e-12))
    # 연복리는 12개월마다 정확히 연 수익률만큼 늘어야 함
    for a, r in zip(CASES['invest'], R['invest']):
        if a[4] == 'y' and a[1] == 0 and a[0]:
            check(f'연복리 검증 {a}', r['value'], a[0] * (1 + Dc(str(a[2])) / 100) ** (a[3] // 12), abs(a[0]) * 1e-9)
    for a, r in zip(CASES['infl'], R['infl']):
        w = py_infl(*a)
        for k in w:
            check(f'물가 {a} {k}', r[k], w[k], max(1e-9, abs(float(w[k])) * 1e-12))
    for a, r in zip(CASES['raise'], R['raise']):
        check(f'연봉인상 {a} 인상 후 연봉', r['newPay'], int((Dc(a[0]) * (1 + Dc(str(a[1])) / 100)).quantize(Dc(1), ROUND_HALF_UP)))
        check(f'연봉인상 {a} 실수령 증가', r['net'], r['chk'], 1e-6)
        check(f'연봉인상 {a} 세전 증가', r['gross'], (r['newPay'] - a[0]) / 12, 1e-6)
        check(f'연봉인상 {a} 빠지는 몫', r['lost'], r['gross'] - r['net'], 1e-6)
    if fails:
        print(f'test_calc: {len(fails)}건 실패 / 전체 {n}건'); print('\n'.join('  ✗ ' + f for f in fails[:40]))
        return 1
    print(f'test_calc: {n}건 모두 통과 ✓')
    return 0


if __name__ == '__main__':
    sys.exit(main())
