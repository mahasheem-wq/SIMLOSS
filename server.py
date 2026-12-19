from pathlib import Path
from flask import Flask, jsonify, request, send_from_directory
import opendssdirect as dss
import numpy as np
ROOT=Path(__file__).parent
app=Flask(__name__)
def snapshot(hour, feeder, kw):
 dss.Basic.ClearAll()
 commands=['New Circuit.Grid basekv=11 pu=1 phases=3 bus1=source','New Transformer.T1 phases=3 windings=2 buses=(source,lv) conns=(delta,wye) kvs=(11,0.4) kvas=(500,500) %Rs=(0.5,0.5) xhl=4 %noloadloss=0.2','Set VoltageBases=[11,0.4]']
 for f in range(1,5):
  commands.append(f'New Line.F{f} bus1=lv.1.2.3.0 bus2=f{f}end.1.2.3.0 phases=3 length=0.22 units=km r1=0.32 x1=0.09 r0=0.85 x0=0.25 c1=0 c0=0')
  for c in range(1,6):
   ph=(c-1)%3+1
   commands.append(f'New Load.F{f}C{c} bus1=f{f}end.{ph}.0 phases=1 conn=wye kv=0.23094 kw=2 pf=0.96')
  commands.append(f'New Load.U{f} bus1=f{f}end.1.0 phases=1 conn=wye kv=0.23094 kw=0.001 pf=0.95')
 for command in commands:dss.Text.Command(command)
 dss.Text.Command('CalcVoltageBases')
 shape=0.42+0.55*np.exp(-0.5*((hour-20)/3.2)**2)+0.24*np.exp(-0.5*((hour-8)/2.3)**2)
 for f in range(1,5):
  for c in range(1,6):
   dss.Loads.Name(f'F{f}C{c}');dss.Loads.kW((1+0.25*c+0.15*f)*shape)
  dss.Loads.Name(f'U{f}');dss.Loads.kW(kw if f==feeder and 18<=hour<23 and kw>0 else 0.001)
 dss.Text.Command('Solve')
 if not dss.Solution.Converged():raise RuntimeError('Power flow did not converge')
 results=[]
 for f in range(1,5):
  met=0
  for c in range(1,6):
   dss.Loads.Name(f'F{f}C{c}');met+=dss.Loads.kW()
  dss.Circuit.SetActiveElement(f'Line.F{f}')
  p=dss.CktElement.Powers();n=dss.CktElement.NumConductors()
  incoming=sum(p[0:2*n:2]);injected=kw if f==feeder and 18<=hour<23 else 0
  results.append(dict(feeder=f,metered_kw=round(met,3),incoming_kw=round(incoming,3),unexplained_kw=round(incoming-met,3),injected_kw=injected))
 return dict(hour=hour,feeders=results,technical_loss_kw=round(dss.Circuit.Losses()[0]/1000,3),converged=True)
@app.get('/')
def home():return send_from_directory(ROOT,'index.html')
@app.get('/api/simulate')
def simulate():
 try:
  hour=float(request.args.get('hour',20));feeder=int(request.args.get('feeder',3));kw=float(request.args.get('kw',0))
  if not (0<=hour<24 and 1<=feeder<=4 and 0<=kw<=30):return jsonify(error='Invalid input'),400
  return jsonify(snapshot(hour,feeder,kw))
 except Exception as e:return jsonify(error=str(e)),500
if __name__=='__main__':app.run(host='127.0.0.1',port=5000)
