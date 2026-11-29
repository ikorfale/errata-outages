"""Parse incident.io history pages of status.supabase.com into incidents.json (re-runnable)."""
import json,glob,sys,os
d=os.path.dirname(os.path.abspath(__file__))
out={}
for f in sorted(glob.glob(os.path.join(d,'raw','p*.html'))):
    s=open(f).read()
    # RSC payload: JSON strings escaped inside self.__next_f.push
    s=s.replace('\\\\','\x00').replace('\\"','"').replace('\x00','\\')
    i=s.find('{"incidents":[')
    n=0
    while i>=0:
        arr,_=json.JSONDecoder().raw_decode(s,i+13)
        for x in arr:
            out[x['id']]=x; n+=1
        i=s.find('{"incidents":[',i+1)
    ps=sorted(x['published_at'] for x in out.values())
    print(os.path.basename(f),n,len(out),ps[0][:10],ps[-1][:10],file=sys.stderr)
json.dump(list(out.values()),open(os.path.join(d,'incidents.json'),'w'))
