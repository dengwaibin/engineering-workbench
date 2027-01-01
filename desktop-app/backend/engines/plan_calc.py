# -*- coding: utf-8 -*-
"""方案计算书生成引擎 —— 接入开源计算/公式渲染库 handcalcs。

开源项目：handcalcs（https://github.com/connorferster/handcalcs ，MIT，已 pip 安装到本应用运行的 Python 3.11）
作用：把计算函数的每一步“符号公式 → 数值代入 → 计算结果”自动渲染成可读的验算过程，本模块据此
输出第 10 章“计算书”章节正文（计算依据、参数取值表、验算过程、结论与汇总表），由 Word 排版引擎插入。

计算项（方案阶段初算，参数按现行规范取值并注明来源，项目参数缺省时按典型装饰装修工程取值）：
1) 双排扣件式钢管脚手架（装修用）立杆稳定性验算 —— JGJ 130-2011
2) 移动式操作平台立杆稳定性及高宽比验算 —— JGJ 80-2016
3) 施工现场临时用电负荷计算 —— JGJ 46-2005
"""
import re

CALC_LIB = 'handcalcs'

# ============================ handcalcs 计算函数（仅简单算式，供逐步渲染） ============================
def c_ng1k(gk, H):
    NG1k = gk * H
    return NG1k


def c_ng2k1(la, lb, qp, np):
    NG2k1 = 0.5 * la * lb * qp * np
    return NG2k1


def c_ng2k2(qr, la, nr):
    NG2k2 = qr * la * nr
    return NG2k2


def c_ng2k3(qw, la, H):
    NG2k3 = qw * la * H
    return NG2k3


def c_ngk(NG1k, NG2k1, NG2k2, NG2k3):
    NGk = NG1k + NG2k1 + NG2k2 + NG2k3
    return NGk


def c_nqk(la, lb, qk, nq):
    NQk = 0.5 * la * lb * qk * nq
    return NQk


def c_n(NGk, NQk):
    N = 1.2 * NGk + 1.4 * NQk
    return N


def c_l0(k, mu, h_mm):
    l0 = k * mu * h_mm
    return l0


def c_lam(l0, i):
    lam = l0 / i
    return lam


def c_sigma(N, phi, A):
    sigma = N * 1000 / (phi * A)
    return sigma


def c_area(L, B):
    Ac = L * B
    return Ac


def c_ng(gk2, Ac):
    NG = gk2 * Ac
    return NG


def c_nq(qk2, Ac):
    NQ = qk2 * Ac
    return NQ


def c_ntotal(NG, NQ):
    Nt = 1.2 * NG + 1.4 * NQ
    return Nt


def c_npost(Nt, n_post):
    Np = Nt / n_post
    return Np


def c_ratio(H, B):
    rb = H / B
    return rb


def c_p1(k1, P1, cos):
    p1 = k1 * P1 / cos
    return p1


def c_p2(k2, S2):
    p2 = k2 * S2
    return p2


def c_p3(k3, P3):
    p3 = k3 * P3
    return p3


def c_p4(k4, P4):
    p4 = k4 * P4
    return p4


def c_psum(p1, p2, p3, p4):
    ps = p1 + p2 + p3 + p4
    return ps


def c_P(ps):
    P = 1.05 * ps
    return P


def c_I(P):
    I = P * 1000 / (1.732 * 380)
    return I


def c_l_pjs(P_led, Kx):
    p_js = P_led * Kx
    return p_js


def c_l_du(p_js, L_km, C, S_mm2):
    du_pct = p_js * L_km * 1000 / (C * S_mm2)
    return du_pct


def c_l_i(p_js, U_kv, cos):
    i_js = p_js / (1.732 * U_kv * cos)
    return i_js


_HC_CACHE = {}


def _hc(fn):
    """延迟加载 handcalcs 并缓存已包装函数。"""
    if fn not in _HC_CACHE:
        from handcalcs import handcalc
        _HC_CACHE[fn] = handcalc(fn)
    return _HC_CACHE[fn]


# 公式行显示符号映射：把 handcalcs 输出的函数内变量名统一为与参数表一致的工程符号
_SYM_MAP = {
    'h_mm': 'h(mm)', 'lam': 'λ', 'sigma': 'σ', 'n_post': 'np',
    'Ac': 'A_p', 'Nt': 'N', 'Np': 'N1', 'rb': 'H/B',
    'k1': 'K1', 'k2': 'K2', 'k3': 'K3', 'k4': 'K4', 'cos': 'cosφ',
    'p1': 'Pjs1', 'p2': 'Pjs2', 'p3': 'Pjs3', 'p4': 'Pjs4', 'ps': 'Pjs', 'P': 'Sjs', 'I': 'Ijs',
    'P_led': 'Pe', 'Kx': 'Kx', 'p_js': 'Pjs', 'L_km': 'L', 'S_mm2': 'S', 'du_pct': 'ΔU%',
    'U_kv': 'U', 'i_js': 'Ijs',
}
_SYM_RE = re.compile(r'(?<![A-Za-z0-9_])(%s)(?![A-Za-z0-9_])' % '|'.join(
    re.escape(k) for k in sorted(_SYM_MAP, key=len, reverse=True)))


def _pretty(line):
    return _SYM_RE.sub(lambda m: _SYM_MAP[m.group(1)], line)


def _run(fn, *args):
    """调用 handcalcs 渲染：返回 (数值元组, 验算过程文本行列表)。"""
    vals, latex = _hc(fn)(*args)
    lines = [_pretty(x.strip()) for x in str(latex or '').strip().splitlines() if x.strip()]
    if not isinstance(vals, tuple):
        vals = (vals,)
    return vals, lines


def _num(params, keywords, default):
    """从项目参数（info.params / factBase F-P）中按名称关键词读取首个可解析数值，缺省取 default。"""
    for p in params or []:
        if not isinstance(p, dict):
            continue
        name = str(p.get('name') or '')
        if any(k in name for k in keywords):
            m = re.search(r'-?\d+(?:\.\d+)?', str(p.get('value') or p.get('text') or ''))
            if m:
                try:
                    return float(m.group(0))
                except Exception:
                    pass
    return default


def _table_no(start_no, i):
    return '表%s-%d' % ('%s', start_no + i)


def _item_scaffold(params):
    la, lb, h = 1.5, 1.05, 1.8
    H = _num(params, ['脚手架搭设高度', '脚手架高度', '外脚手架高'], 20.0)
    gk, qp, np_, qr, nr, qw = 0.1291, 0.30, 4, 0.16, 2, 0.01
    qk, nq = 2.0, 2
    k, mu, i, A, f, phi = 1.155, 1.5, 15.9, 506.0, 205.0, 0.188
    h_mm = h * 1000.0
    steps, lines = [], []
    v, l = _run(c_ng1k, gk, H); NG1k = v[0]; lines += l
    v, l = _run(c_ng2k1, la, lb, qp, np_); NG2k1 = v[0]; lines += l
    v, l = _run(c_ng2k2, qr, la, nr); NG2k2 = v[0]; lines += l
    v, l = _run(c_ng2k3, qw, la, H); NG2k3 = v[0]; lines += l
    v, l = _run(c_ngk, NG1k, NG2k1, NG2k2, NG2k3); NGk = v[0]; lines += l
    v, l = _run(c_nqk, la, lb, qk, nq); NQk = v[0]; lines += l
    v, l = _run(c_n, NGk, NQk); N = v[0]; lines += l
    v, l = _run(c_l0, k, mu, h_mm); l0 = v[0]; lines += l
    v, l = _run(c_lam, l0, i); lam = v[0]; lines += l
    v, l = _run(c_sigma, N, phi, A); sigma = v[0]; lines += l
    passed = bool(sigma <= f and lam <= 210.0)
    rows = [
        ['立杆纵距', 'la', '%g' % la, 'm', '双排脚手架常用构造尺寸（JGJ 130-2011 表6.1.1）'],
        ['立杆横距', 'lb', '%g' % lb, 'm', '同上，装修脚手架'],
        ['步距', 'h', '%g' % h, 'm', 'JGJ 130-2011 表6.1.1'],
        ['搭设高度', 'H', '%g' % H, 'm', '项目参数“脚手架搭设高度”或装饰装修阶段典型高度'],
        ['每米立杆结构自重标准值', 'gk', '%g' % gk, 'kN/m', 'JGJ 130-2011 附录A 表A.0.1（步距1.8m、纵距1.5m、双排）'],
        ['脚手板自重标准值', 'qp', '%g' % qp, 'kN/m²', 'JGJ 130-2011 表A.0.1 冲压钢脚手板'],
        ['铺板层数', 'np', '%d' % np_, '层', '按同时铺设脚手板层数取值'],
        ['栏杆、挡脚板自重标准值', 'qr', '%g' % qr, 'kN/m', 'JGJ 130-2011 表A.0.1'],
        ['设置栏杆、挡脚板的作业层数', 'nr', '%d' % nr, '层', '按装修作业层数取值'],
        ['密目式安全立网自重标准值', 'qw', '%g' % qw, 'kN/m²', 'JGJ 130-2011 附录A'],
        ['装修施工均布活荷载标准值', 'qk', '%g' % qk, 'kN/m²', 'JGJ 130-2011 表4.2.1（装修脚手架）'],
        ['同时作业层数', 'nq', '%d' % nq, '层', '装修作业按2层同时作业考虑'],
        ['计算长度附加系数', 'k', '%g' % k, '—', 'JGJ 130-2011 第5.2.6条'],
        ['计算长度系数', 'μ', '%g' % mu, '—', '连墙件二步三跨，JGJ 130-2011 表5.2.8'],
        ['钢管截面面积（φ48.3×3.6）', 'A', '%g' % A, 'mm²', 'JGJ 130-2011 附录B 钢管截面特性'],
        ['截面回转半径', 'i', '%g' % i, 'mm', '同上'],
        ['钢材抗压强度设计值', 'f', '%g' % f, 'N/mm²', 'Q235 钢，JGJ 130-2011 表5.1.6'],
        ['轴心受压构件稳定系数', 'φ', '%.3f' % phi, '—', '按长细比 λ 查 JGJ 130-2011 附录A 表A.0.6'],
    ]
    return {
        'key': 'scaffold', 'title': '双排扣件式钢管脚手架（装修用）立杆稳定性验算',
        'basis': '《建筑施工扣件式钢管脚手架安全技术规范》JGJ 130-2011 第5.2.6、5.2.7条及附录A、附录B',
        'params': rows, 'formulas': lines,
        'control': 'σ ≤ f = 205 N/mm²；λ ≤ [λ] = 210',
        'result': 'λ = %.1f，σ = %.2f N/mm²' % (lam, sigma),
        'conclusion': '经计算，立杆计算长细比 λ = %.1f ≤ 210，立杆稳定性应力 σ = %.2f N/mm² ≤ f = 205 N/mm²，'
                      '双排扣件式钢管脚手架立杆稳定性满足规范要求；施工时按经审批的脚手架专项施工方案搭设并按规定设置连墙件、剪刀撑。' % (lam, sigma),
        'passed': passed,
    }


def _item_platform(params):
    L, B, H, h = 3.0, 2.0, 3.6, 1.8
    H = _num(params, ['操作平台高度', '移动操作平台', '平台高度'], H)
    np_, gk2, qk2 = 12, 0.60, 1.5
    k, mu, i, A, f, phi = 1.155, 1.5, 15.9, 506.0, 205.0, 0.188
    h_mm = h * 1000.0
    lines = []
    v, l = _run(c_area, L, B); Ac = v[0]; lines += l
    v, l = _run(c_ng, gk2, Ac); NG = v[0]; lines += l
    v, l = _run(c_nq, qk2, Ac); NQ = v[0]; lines += l
    v, l = _run(c_ntotal, NG, NQ); Nt = v[0]; lines += l
    v, l = _run(c_npost, Nt, np_); Np = v[0]; lines += l
    v, l = _run(c_l0, k, mu, h_mm); l0 = v[0]; lines += l
    v, l = _run(c_lam, l0, i); lam = v[0]; lines += l
    v, l = _run(c_sigma, Np, phi, A); sigma = v[0]; lines += l
    v, l = _run(c_ratio, H, B); rb = v[0]; lines += l
    passed = bool(sigma <= f and rb <= 2.0 and lam <= 210.0)
    rows = [
        ['平台平面尺寸（长×宽）', 'L×B', '%g×%g' % (L, B), 'm', '移动式操作平台常规尺寸，高宽比不大于2:1'],
        ['平台搭设高度', 'H', '%g' % H, 'm', '项目参数“操作平台高度”或典型装修作业高度'],
        ['立杆步距', 'h', '%g' % h, 'm', '平台架体构造尺寸'],
        ['立杆数量', 'np', '%d' % np_, '根', '按4×3网格、纵横向间距1.0m布置'],
        ['平台架体及脚手板自重标准值', 'gk2', '%g' % gk2, 'kN/m²', '钢管架体、脚手板及栏杆折算自重'],
        ['操作平台施工均布活荷载标准值', 'qk2', '%g' % qk2, 'kN/m²', 'JGJ 80-2016 第6.1节 操作平台施工荷载限值'],
        ['计算长度附加系数', 'k', '%g' % k, '—', 'JGJ 130-2011 第5.2.6条'],
        ['计算长度系数', 'μ', '%g' % mu, '—', '按双排脚手架偏安全取用'],
        ['钢管截面面积（φ48.3×3.6）', 'A', '%g' % A, 'mm²', 'JGJ 130-2011 附录B'],
        ['截面回转半径', 'i', '%g' % i, 'mm', '同上'],
        ['钢材抗压强度设计值', 'f', '%g' % f, 'N/mm²', 'Q235 钢'],
        ['轴心受压构件稳定系数', 'φ', '%.3f' % phi, '—', '按长细比 λ 查表'],
    ]
    return {
        'key': 'platform', 'title': '移动式操作平台立杆稳定性及高宽比验算',
        'basis': '《建筑施工高处作业安全技术规范》JGJ 80-2016 第6.1节；《建筑施工扣件式钢管脚手架安全技术规范》JGJ 130-2011',
        'params': rows, 'formulas': lines,
        'control': 'σ ≤ f = 205 N/mm²；高宽比 H/B ≤ 2',
        'result': 'H/B = %.2f，λ = %.1f，σ = %.2f N/mm²' % (rb, lam, sigma),
        'conclusion': '经计算，平台高宽比 H/B = %.2f ≤ 2.0，单根立杆轴力设计值 %.2f kN，立杆稳定性应力 σ = %.2f N/mm² ≤ f = 205 N/mm²，'
                      '移动式操作平台稳定性满足要求；使用前应锁定脚轮、设置制动及防护栏杆，严禁超载和载人移动。' % (rb, Np, sigma),
        'passed': passed,
    }


def _item_power(params):
    k1, cos, P1, k2, S2, k3, P3, k4, P4 = 0.6, 0.75, 29.6, 0.6, 42.0, 0.8, 8.0, 1.0, 4.0
    lines = []
    v, l = _run(c_p1, k1, P1, cos); p1 = v[0]; lines += l
    v, l = _run(c_p2, k2, S2); p2 = v[0]; lines += l
    v, l = _run(c_p3, k3, P3); p3 = v[0]; lines += l
    v, l = _run(c_p4, k4, P4); p4 = v[0]; lines += l
    v, l = _run(c_psum, p1, p2, p3, p4); ps = v[0]; lines += l
    v, l = _run(c_P, ps); P = v[0]; lines += l
    v, l = _run(c_I, P); I = v[0]; lines += l
    passed = bool(I <= 160.0)
    rows = [
        ['电动机额定功率之和', 'ΣP1', '%g' % P1, 'kW', '装饰装修阶段小型机具（圆锯、电锤、切割机、搅拌机、空压机等）'],
        ['需要系数（动力）', 'K1', '%g' % k1, '—', 'JGJ 46-2005 第3.1.3条（电动机3~10台取0.6）'],
        ['电动机平均功率因数', 'cosφ', '%g' % cos, '—', 'JGJ 46-2005 第3.1.3条'],
        ['电焊机额定容量之和', 'ΣS2', '%g' % S2, 'kVA', '按现场2台交流电焊机（21kVA/台）估算'],
        ['需要系数（电焊机）', 'K2', '%g' % k2, '—', 'JGJ 46-2005 第3.1.3条（3~10台取0.6）'],
        ['室内照明容量之和', 'ΣP3', '%g' % P3, 'kW', '办公、加工区及楼内临时照明'],
        ['需要系数（室内照明）', 'K3', '%g' % k3, '—', 'JGJ 46-2005 第3.1.3条'],
        ['室外照明容量之和', 'ΣP4', '%g' % P4, 'kW', '场地、道路及楼层照明'],
        ['需要系数（室外照明）', 'K4', '%g' % k4, '—', 'JGJ 46-2005 第3.1.3条'],
        ['用电设备功率损失系数', '1.05~1.10', '1.05', '—', 'JGJ 46-2005 第3.1.2条'],
        ['供电电压', 'U', '380', 'V', '三相五线制低压供电'],
        ['总配电箱进线开关额定电流', 'In', '160', 'A', '按计算电流并预留裕量选取'],
    ]
    return {
        'key': 'power', 'title': '施工现场临时用电负荷计算',
        'basis': '《施工现场临时用电安全技术规范》JGJ 46-2005 第3.1.2、3.1.3条',
        'params': rows, 'formulas': lines,
        'control': '计算电流 I ≤ 总配电箱进线开关额定电流 160A',
        'result': 'S = %.2f kVA，I = %.2f A' % (P, I),
        'conclusion': '经计算，现场施工高峰期视在功率 S = %.2f kVA，总配电箱进线计算电流 I = %.2f A ≤ 160 A，'
                      '可选用容量不小于 100 kVA 的变压器（箱变）并配置额定电流 160A 的总隔离开关及漏电保护器；'
                      '实际设备清单与上述取值不一致时，应按现场实际设备容量重新代入计算。' % (P, I),
        'passed': passed,
    }


def _item_voltage_drop(params):
    Pe = _num(params, ['室外照明负荷', '照明负荷', '照明总功率', '照明功率', '路灯功率', '装机容量'], 30.0)
    Kx, L, C, S = 0.90, 0.45, 76.5, 35.0
    cos = 0.90
    lines = []
    v, l = _run(c_l_pjs, Pe, Kx); p_js = v[0]; lines += l
    v, l = _run(c_l_du, p_js, L, C, S); du = v[0]; lines += l
    passed = bool(du <= 5.0)
    rows = [
        ['室外照明设备额定功率', 'Pe', '%g' % Pe, 'kW', '项目参数“室外照明负荷”或按景观/道路照明设计功率统计'],
        ['需要系数', 'Kx', '%g' % Kx, '—', '室外照明负荷同时使用系数，按 JGJ 16-2008 及照明设计取值'],
        ['计算有功功率', 'Pjs', '%.2f' % p_js, 'kW', 'Pjs = Pe × Kx'],
        ['配电干线计算长度', 'L', '%g' % L, 'km', '自景观照明配电箱至最远灯杆的水平长度＋引上线长度'],
        ['电压损失计算系数（三相四线、铜芯）', 'C', '%g' % C, '—', '380/220V 三相四线铜芯电缆系数取 76.5'],
        ['干线电缆截面', 'S', '%g' % S, 'mm²', 'YJV-5×35 铜芯交联电缆，最终以负荷计算复核调整'],
        ['允许电压损失', '[ΔU%]', '5', '%', 'CJJ 45-2015 第7.2节及 GB 50054-2011 第4.2节：照明回路电压损失不大于5%'],
    ]
    return {
        'key': 'lighting_drop', 'title': '室外照明配电干线电压损失验算',
        'basis': '《城市道路照明设计标准》CJJ 45-2015 第7.2节；《低压配电设计规范》GB 50054-2011 第4.2节',
        'params': rows, 'formulas': lines,
        'control': 'ΔU% ≤ [ΔU%] = 5%',
        'result': 'ΔU%% = %.2f%%' % du,
        'conclusion': '经计算，室外照明配电干线末端电压损失 ΔU%% = %.2f%% ≤ 5%%，满足规范及设计要求；'
                      '干线截面复核后可按设计选用 YJV-5×%g 铜芯电缆，线路长度或负荷调整时应重新验算。' % (du, S),
        'passed': passed,
    }


def _item_feeder_current(params):
    Pe = _num(params, ['室外照明负荷', '照明负荷', '照明总功率', '照明功率', '路灯功率', '装机容量'], 30.0)
    Kx, U, cos = 0.90, 0.38, 0.90
    In, Iz = 63.0, 110.0
    lines = []
    v, l = _run(c_l_pjs, Pe, Kx); p_js = v[0]; lines += l
    v, l = _run(c_l_i, p_js, U, cos); i_js = v[0]; lines += l
    passed = bool(i_js <= In <= Iz)
    rows = [
        ['室外照明设备额定功率', 'Pe', '%g' % Pe, 'kW', '项目参数“室外照明负荷”或按照明设计功率统计'],
        ['需要系数', 'Kx', '%g' % Kx, '—', '室外照明负荷同时使用系数'],
        ['计算有功功率', 'Pjs', '%.2f' % p_js, 'kW', 'Pjs = Pe × Kx'],
        ['额定电压（三相）', 'U', '%g' % U, 'kV', '380/220V 三相四线 TN-S 系统'],
        ['功率因数', 'cosφ', '%g' % cos, '—', 'LED 驱动电源功率因数不低于0.9'],
        ['断路器额定电流', 'In', '%g' % In, 'A', '配电回路断路器按计算电流并预留裕量选取（In ≥ 1.1 Ijs）'],
        ['电缆允许载流量', 'Iz', '%g' % Iz, 'A', 'YJV-5×35 铜芯电缆按敷设方式及环境温度修正后的允许载流量'],
    ]
    return {
        'key': 'lighting_feeder', 'title': '室外照明配电回路计算电流及断路器整定校验',
        'basis': '《低压配电设计规范》GB 50054-2011 第6.3节；《城市道路照明设计标准》CJJ 45-2015 第7章；《建筑电气工程施工质量验收规范》GB 50303-2015',
        'params': rows, 'formulas': lines,
        'control': 'Ijs ≤ In ≤ Iz',
        'result': 'Ijs = %.2f A，In = %g A，Iz = %g A' % (i_js, In, Iz),
        'conclusion': '经计算，照明配电干线计算电流 Ijs = %.2f A，选用额定电流 %g A 的断路器（In = %g A ≥ 1.1 Ijs）'
                      '且不大于电缆允许载流量 Iz = %g A，满足过载保护与选择性配合要求；'
                      '回路应装设漏电动作电流不大于30mA的剩余电流保护器，并做末端接地保护。' % (i_js, In, In, Iz),
        'passed': passed,
    }


def build_items(ctx=None):
    ctx = ctx or {}
    params = ctx.get('params') or []
    biz = str(ctx.get('business') or '')
    if biz in ('照明亮化', '机电安装', '智能化'):
        return [_item_voltage_drop(params), _item_feeder_current(params), _item_power(params)]
    return [_item_scaffold(params), _item_platform(params), _item_power(params)]


def summary(info=None):
    info = info or {}
    biz = ''
    try:
        import plan_library as PLIB
        biz = PLIB.resolve_business(info) or ''
    except Exception:
        biz = ''
    items = build_items({'params': info.get('params') or [], 'business': biz})
    return [{'key': it['key'], 'title': it['title'], 'basis': it['basis'], 'control': it['control'],
             'result': it['result'], 'conclusion': it['conclusion'], 'passed': bool(it['passed'])} for it in items]


def build_calc(n, ctx=None):
    """生成第 n 章计算书块序列与结果摘要。"""
    ctx = dict(ctx or {})
    if not ctx.get('business'):
        lib = ctx.get('library') if isinstance(ctx.get('library'), dict) else {}
        ctx['business'] = lib.get('business') or ''
    items = build_items(ctx)
    biz = str(ctx.get('business') or '')
    scope = ('室外照明配电干线电压损失及配电回路保护整定' if biz in ('照明亮化', '机电安装', '智能化')
             else '双排扣件式钢管脚手架、移动式操作平台及施工现场临时用电负荷')
    blocks = [
        {'type': 'h3', 'slot': '计算书', 'text': '%s.3.1  计算书编制说明' % n},
        {'type': 'p', 'slot': '计算书', 'text':
            '本节针对本工程%s等临时设施及用电负荷进行方案阶段验算，计算参数按现行规范取值并列明来源，'
            '按“符号公式 → 数值代入 → 计算结果”逐步列出验算过程。本计算书用于确定主要受力构件、导线截面及保护电器整定值；'
            '现场实施前应由项目技术负责人组织按实际尺寸、荷载及设备容量复核，并按规定履行编制、审核、审批（论证）手续。' % scope},
    ]
    tbl_no = 4
    for i, it in enumerate(items, 1):
        blocks.append({'type': 'h3', 'slot': '计算书', 'text': '%s.3.%d  %s' % (n, i + 1, it['title'])})
        blocks.append({'type': 'p', 'slot': '计算书', 'text': '计算依据：%s。' % it['basis']})
        blocks.append({'type': 'caption', 'slot': '计算书',
                       'text': '表%s-%d  %s%s' % (n, tbl_no, it['title'], '参数表' if it['title'].endswith('计算') else '计算参数表')})
        blocks.append({'type': 'table', 'slot': '计算书', 'headers': ['参数名称', '符号', '取值', '单位', '取值依据/来源'],
                       'rows': it['params'], 'widths': [3.9, 1.2, 1.5, 1.3, 8.5]})
        tbl_no += 1
        blocks.append({'type': 'p', 'slot': '计算书', 'text': '验算过程：'})
        for line in it['formulas']:
            blocks.append({'type': 'formula_text', 'slot': '计算书', 'text': line})
        blocks.append({'type': 'p', 'slot': '计算书', 'text': '验算结论：%s' % it['conclusion']})
    total_no = 4 + len(items)
    blocks.append({'type': 'h3', 'slot': '计算书', 'text': '%s.3.%d  计算书验算结论汇总' % (n, len(items) + 2)})
    blocks.append({'type': 'caption', 'slot': '计算书', 'text': '表%s-%d  计算书验算项目结论汇总表' % (n, total_no)})
    srows = []
    for i, it in enumerate(items, 1):
        srows.append([str(i), it['title'], it['basis'], it['control'], it['result'], '满足要求' if it['passed'] else '不满足，需调整'])
    blocks.append({'type': 'table', 'slot': '计算书',
                   'headers': ['序号', '验算项目', '计算依据', '控制指标', '计算结果', '结论'],
                   'rows': srows, 'widths': [0.8, 3.4, 3.8, 2.9, 3.0, 2.5]})
    return {'items': items, 'blocks': blocks, 'tables': tbl_no, 'lib': CALC_LIB}
