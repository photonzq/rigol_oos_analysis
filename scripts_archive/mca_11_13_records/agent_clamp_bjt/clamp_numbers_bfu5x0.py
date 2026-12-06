# BFU530 / BFU550 die models (NXP BFU5XX_family_SPICE_GP_v2, Nov 2013), same equations as clamp_numbers.py
import importlib.util, os, io, contextlib
spec = importlib.util.spec_from_file_location('cn', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'clamp_numbers.py'))
with contextlib.redirect_stdout(io.StringIO()):
    cn = importlib.util.module_from_spec(spec); spec.loader.exec_module(cn)
base = cn.M['BFU520A (NXP, SOT23)']
models = {
 'BFU530A (SOT23)': dict(base, IS=95.32e-18, IKF=336.96e-3, ISE=119.20e-15, RB=0.87, RE=0.44, RC=0.67, CJE=674.72e-15, CPKG=65e-15+95e-15+255e-15),
 'BFU550A (SOT23)': dict(base, IS=119.15e-18, IKF=421.20e-3, ISE=149.00e-15, RB=0.70, RE=0.36, RC=0.54, CJE=843.40e-15, CPKG=65e-15+95e-15+255e-15),
}
for n, p in models.items():
    I25, _ = cn.bjt_current(p, 0.33, 25.0); I55, _ = cn.bjt_current(p, 0.33, 55.0)
    print('%-18s I_user=%.3e I25=%.3e I55=%.3e V1m=%.3f C0=%.3f pF' % (n, cn.user_formula(p), I25, I55, cn.bjt_v_at(p, 1e-3), (p['CJE']+p['CPKG'])*1e12))
