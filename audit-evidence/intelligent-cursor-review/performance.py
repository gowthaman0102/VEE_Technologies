import json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
out=Path(__file__).parent
with sync_playwright() as pw:
    b=pw.chromium.launch(channel="chrome")
    p=b.new_page(viewport=dict(width=1440,height=900))
    p.add_init_script("localStorage.setItem('nova.motion','minimal')")
    p.goto("http://127.0.0.1:3000/",wait_until="domcontentloaded")
    p.wait_for_function("!localStorage.getItem('nova.motion')")
    p.locator(".nova-spotlight").first.wait_for()
    p.wait_for_timeout(1500)
    c=p.context.new_cdp_session(p)
    c.send("Performance.enable")
    def metrics():
        return {i['name']:i['value'] for i in c.send("Performance.getMetrics")["metrics"] if i["name"] in ["LayoutCount","RecalcStyleCount","JSHeapUsedSize","TaskDuration","LayoutDuration","RecalcStyleDuration","Timestamp","JSEventListeners"]}
    p.evaluate("""()=>{
      window.longTasks=[];window.shifts=[];
      new PerformanceObserver(l=>longTasks.push(...l.getEntries().map(e=>e.duration))).observe({type:'longtask'});
      new PerformanceObserver(l=>shifts.push(...l.getEntries().map(e=>e.value))).observe({type:'layout-shift'});
    }""")
    data=dict(browser=b.version,start=metrics())
    data["sample"]=p.evaluate("""async()=>{
      const t=[],top=document.querySelector('.nova-spotlight').getBoundingClientRect().y;
      let last=performance.now();
      for(let i=0;i<300;i++){
        const x=650+590*Math.sin(i/18), y=i<150?top+65:35+200*(1+Math.cos(i/7));
        document.elementFromPoint(x,y).dispatchEvent(new PointerEvent('pointermove',{pointerType:'mouse',clientX:x,clientY:y,bubbles:true}));
        await new Promise(requestAnimationFrame);
        const now=performance.now();t.push(now-last);last=now;
      }
      t.sort((a,b)=>a-b);
      return {fps:300000/t.reduce((a,b)=>a+b),median:t[150],p95:t[285],over32:t.filter(n=>n>32).length,longTasks,shifts}
    }""")
    data["end"]=metrics()
    import collections
    counts=collections.Counter()
    c.on("Tracing.dataCollected",lambda p:counts.update(e["name"] for e in p["value"] if e["name"] in ("Paint","CompositeLayers","Layerize","Commit","RasterTask")))
    c.send("Tracing.start",dict(categories="devtools.timeline,disabled-by-default-devtools.timeline",transferMode="ReportEvents"))
    p.mouse.move(1,1)
    for i in range(130):
        p.mouse.move(30+i*9,490 if i%2 else 485)
    p.wait_for_timeout(450)
    data["realPointer"]=metrics()
    c.send("Tracing.end")
    p.wait_for_timeout(450)
    data["traceCounts"]=dict(counts)
    p.wait_for_timeout(1500)
    data["idle"]=metrics()
    print(data,flush=True)
    (out/(sys.argv[1]+".json")).write_text(json.dumps(data,indent=2))
    b.close()
