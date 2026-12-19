import csv, io, time
from flask import Flask, jsonify, request, Response, send_from_directory
import numpy as np
import opendssdirect as dss
from pathlib import Path
app=Flask(__name__)
ROOT=Path(__file__).resolve().parent
CACHE={}

def build():
 dss.Basic.ClearAll()
 cmds=['New Circuit.SIMLOSS basekv=11 pu=1 phases=3 bus1=source','New Transformer.T1 phases=3 windings=2 buses=(source,lv) conns=(delta,wye) kvs=(11,0.4) kvas=(500,500) %Rs=(0.5,0.5) xhl=4 %noloadloss=0.2','Set VoltageBases=[11,0.4]']
 for f in range(1,5):
  cmds.append(f'New Line.F{f} bus1=lv.1.2.3.0 bus2=f{f}end.1.2.3.0 phases=3 length=0.22 units=km r1=0.32 x1=0.09 r0=0.85 x0=0.25 c1=0 c0=0')
  for c in range(1,6):
   ph=(c-1)%3+1
   cmds.append(f'New Load.F{f}C{c} bus1=f{f}end.{ph}.0 phases=1 conn=wye kv=0.23094 kw=2 pf=0.96')
 for cmd in cmds:dss.Text.Command(cmd)
 dss.Text.Command('CalcVoltageBases')

def simulate(days=30,seed=42):
 build(); rng=np.random.default_rng(seed)
 base=rng.uniform(1.2,2.4,(4,5)); rows=[]; start=time.monotonic()
 for step in range(days*96):
  day=step//96; hour=(step%96)/4
  shape=.42+.55*np.exp(-.5*((hour-20)/3.2)**2)+.24*np.exp(-.5*((hour-8)/2.3)**2)
  weekend=1.08 if day%7 in (5,6) else 1
  met=[]
  for f in range(1,5):
   total=0
   for c in range(1,6):
    kw=float(base[f-1,c-1]*shape*weekend*rng.uniform(.85,1.15))
    dss.Loads.Name(f'F{f}C{c}');dss.Loads.kW(kw);total+=kw
   met.append(total)
  dss.Text.Command('Solve')
  if not dss.Solution.Converged():raise RuntimeError(f'Power flow did not converge at step {step}')
  for f in range(1,5):
   dss.Circuit.SetActiveElement(f'Line.F{f}')
   p=dss.CktElement.Powers();n=dss.CktElement.NumConductors();input_kw=float(sum(p[0:2*n:2]))
   loss=float(dss.CktElement.Losses()[0])/1000
   currents=dss.CktElement.CurrentsMagAng(); amps=max(currents[0:2*n:2])
   dss.Circuit.SetActiveBus(f'f{f}end');v=dss.Bus.puVmagAngle();pu=[v[i] for i in range(0,len(v),2) if v[i]>0]
   rows.append(dict(step=step,day=day+1,hour=hour,feeder=f,input_kw=round(input_kw,5),metered_kw=round(met[f-1],5),technical_loss_kw=round(loss,5),gap_kw=round(input_kw-met[f-1],5),max_current_a=round(amps,4),min_bus_voltage_pu=round(min(pu) if pu else 0,5)))
 return rows,round(time.monotonic()-start,3)

@app.get('/')
def home():return send_from_directory(ROOT,'index.html')
@app.post('/api/run')
def run():
 try:
  payload=request.get_json(silent=True) or {};days=int(payload.get('days',30));seed=int(payload.get('seed',42))
  if days not in (7,30) or not 0<=seed<=100000:return jsonify(error='Choose 7 or 30 days and a valid seed'),400
  rows,elapsed=simulate(days,seed);CACHE['rows']=rows
  return jsonify(rows=rows,seconds=elapsed,steps=days*96,records=len(rows),note='Synthetic normal-operation data; no theft injection or trained detector.')
 except Exception as e:return jsonify(error=str(e)),500
@app.get('/api/export')
def export():
 rows=CACHE.get('rows')
 if not rows:return jsonify(error='Run a simulation first'),404
 buf=io.StringIO();w=csv.DictWriter(buf,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 return Response(buf.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=simloss_baseline.csv'})
if __name__=='__main__':app.run(port=5000)
