# Cross-check: same equations as clamp_numbers.py; (a) MMBT3904 Nexperia 11/2024 model vs the user's simulated
# 1.32 nA (25 C) and 33.3 nA (55 C); (b) BFR181 / BFU710F with simulator-default TNOM = 27 C
# (their files carry ".OPTION TNOM=25" only as a comment).
import importlib.util, sys, os
spec = importlib.util.spec_from_file_location('cn', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'clamp_numbers.py'))
import io, contextlib
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    cn = importlib.util.module_from_spec(spec); spec.loader.exec_module(cn)
p3904 = dict(IS=5.781e-15, NF=1.016, ISE=2.291e-15, NE=1.421, BF=192, IKF=0.05304, VAF=22.03, VAR=100, RB=35, RE=0.01879,
             XTB=1.935, EG=1.11, XTI=4.633, CJE=6.407e-12, VJE=0.681, MJE=0.2929, TF=3.55e-10, CPKG=0)
for T in (25.0, 55.0):
    I, _ = cn.bjt_current(p3904, 0.33, T)
    print('MMBT3904 Nexperia, %.0f C: I(0.33 V) = %.3e A = %.4f %% of 36.6 uA' % (T, I, 100 * I / 36.6e-6))
for name in ('BFR181 v3.0 (Infineon, SOT23)', 'BFU710F (NXP SiGe, SOT343F) B-E only'):
    p = dict(cn.M[name]); p['TNOM'] = 27.0
    I25, _ = cn.bjt_current(p, 0.33, 25.0); I55, _ = cn.bjt_current(p, 0.33, 55.0)
    print('%s with TNOM=27: I25 = %.3e, I55 = %.3e, V(1mA) = %.3f' % (name, I25, I55, cn.bjt_v_at(p, 1e-3)))
# percentages of the 36.6 uA shunt current for the main candidates (TNOM as in clamp_numbers.py)
for name, p in cn.M.items():
    I25, _ = cn.bjt_current(p, 0.33, 25.0); I55, s55 = cn.bjt_current(p, 0.33, 55.0)
    print('%-46s 25C: %.5f %%   55C: %.4f %%' % (name, 100 * I25 / 36.6e-6, 100 * (I55) / 36.6e-6))
