import { galleryMigration } from './gallery-migration.js?v=workflow-revision-2';
/* MapLibre citywide geography adapted from essentiallee/GIS_NEA js/story.js.
 * Analytical funding layers are intentionally not imported into the SoHo story.
 */
export async function createInteractiveMap() {
  const node = document.querySelector('#interactive-map');
  const status = document.querySelector('#interactive-map-status');
  const motionPreference = matchMedia('(prefers-reduced-motion: reduce)');
  let reduce = motionPreference.matches;
  try {
    const gl = await import('https://unpkg.com/maplibre-gl@6/dist/maplibre-gl.mjs');
    const MapLibrary = gl.Map ? gl : gl.default;
    const map = new MapLibrary.Map({container:node,style:{version:8,sources:{},layers:[{id:'paper',type:'background',paint:{'background-color':'#f6f6f4'}}]},center:[-73.98,40.73],zoom:10.3,maxPitch:60,attributionControl:false});
    let active=1,ready=false,migration=null;
    map.addControl(new MapLibrary.AttributionControl({compact:true}),'bottom-right');
    map.addControl(new MapLibrary.ScaleControl({maxWidth:100,unit:'metric'}),'bottom-left');
    const cameras={1:{center:[-73.99,40.73],zoom:10.3},2:{center:[-74.001,40.723],zoom:14.3},3:{center:[-74.001,40.725],zoom:14.5}};
    Object.assign(cameras,{4:{center:[-74.001,40.725],zoom:14.3},5:{center:[-74.004,40.736],zoom:13.1},6:cameras[1],7:cameras[1],8:cameras[1]});
    const labels=[];const chelseaStreets=[];
    let routeCoordinates=[], cumulative=[], routeLength=0, animationFrame=0;
    const empty={type:'FeatureCollection',features:[]};
    function stopRoute(){cancelAnimationFrame(animationFrame);animationFrame=0;}
    function pointAt(progress){
      const distance=Math.max(0,Math.min(1,progress))*routeLength;
      let index=1;while(index<cumulative.length-1&&cumulative[index]<distance)index++;
      const span=cumulative[index]-cumulative[index-1];
      const fraction=span?(distance-cumulative[index-1])/span:0;
      return {index,point:routeCoordinates[index-1].map((v,axis)=>v+(routeCoordinates[index][axis]-v)*fraction)};
    }
    function drawRoute(progress){
      const {index,point}=pointAt(progress);
      map.getSource('proposal').setData({type:'Feature',properties:{accuracy:'Schematic proposal, not a construction sequence'},geometry:{type:'LineString',coordinates:[...routeCoordinates.slice(0,index),point]}});
    }
    function startRoute(){
      stopRoute();
      if(reduce){drawRoute(1);map.getSource('proposal-head').setData(empty);node.dataset.routeAnimation='reduced-motion';return;}
      drawRoute(0);node.dataset.routeAnimation='revealing';
      const start=performance.now();let lastDraw=-Infinity, revealed=false;
      function tick(now){
        if(active!==2||!ready)return;
        // Cap GeoJSON updates to 30fps. Camera motion and route geometry share
        // geographic coordinates, so the animation remains attached while zooming.
        if(now-lastDraw>=1000/30){
          lastDraw=now;const elapsed=now-start;
          const reveal=Math.min(1,elapsed/3200);
          if(!revealed){drawRoute(reveal);revealed=reveal===1;}
          const head=pointAt(elapsed<3200?reveal:((elapsed-3200)%4500)/4500).point;
          map.getSource('proposal-head').setData({type:'Feature',properties:{},geometry:{type:'Point',coordinates:head}});
          node.dataset.routeAnimation=reveal<1?'revealing':'flowing';
        }
        animationFrame=requestAnimationFrame(tick);
      }
      animationFrame=requestAnimationFrame(tick);
    }
    function chapter(n){
      active=n;if(!ready)return;stopRoute();migration?.stop();map.stop();
      map.easeTo({...cameras[n],duration:reduce?0:n===5?650:1600,pitch:0,bearing:0,essential:false});
      for(const layer of ['lomex','lomex-head'])map.setLayoutProperty(layer,'visibility',n===2?'visible':'none');
      map.setPaintProperty('lomex','line-opacity',1);
      if(n===5)migration?.start();
      if(n===2)startRoute();else{node.dataset.routeAnimation='stopped';map.getSource('proposal-head').setData(empty);}
      if(labels[0])labels[0].setLngLat(n===5?[-73.996,40.7195]:[-74.0015,40.725]);
      labels.forEach((marker,i)=>{marker.getElement().hidden=(n===1||map.getZoom()<12.8||n===5)&&i!==0;});chelseaStreets.forEach(m=>m.getElement().hidden=n!==5);
    }
    map.on('zoom',()=>labels.forEach((marker,i)=>{marker.getElement().hidden=(active===1||map.getZoom()<12.8||active===5)&&i!==0;}));
    motionPreference.addEventListener('change',event=>{reduce=event.matches;if(ready&&active===2)chapter(2);});
    map.on('remove',stopRoute);
    map.once('load',async()=>{
      try {
        const urls=['data/processed/map/nyc_basemap.geojson','data/processed/map/manhattan_streets.geojson','data/processed/map/lomex_schematic.geojson'];
        const [base,streets,lomex]=await Promise.all(urls.map(async url=>{const r=await fetch(url);if(!r.ok)throw Error(`Missing map source ${url}`);return r.json();}));
        map.addSource('basemap',{type:'geojson',data:base,attribution:'NYC geography · source: GIS_NEA / NYC DCP / OSM'});
        map.addLayer({id:'borough-land',type:'fill',source:'basemap',filter:['==',['get','kind'],'borough'],paint:{'fill-color':'#ffffff','fill-opacity':1}});
        map.addLayer({id:'water',type:'fill',source:'basemap',filter:['==',['get','kind'],'water'],paint:{'fill-color':'#eceeed','fill-opacity':1}});
        map.addLayer({id:'borough-lines',type:'line',source:'basemap',filter:['==',['get','kind'],'borough'],paint:{'line-color':'#a6aaa8','line-width':1}});
        map.addSource('streets',{type:'geojson',data:streets,attribution:'NYC DCP LION · current street centerlines'});
        map.addLayer({id:'soho-streets',type:'line',source:'streets',minzoom:12,paint:{'line-color':'#cdcfcc','line-width':['interpolate',['linear'],['zoom'],12,.5,16,2]}});
        for(const name of ['WEST 21 STREET','WEST 22 STREET','WEST 23 STREET','WEST 25 STREET','WEST 27 STREET','10 AVENUE','11 AVENUE']){
          const candidates=streets.features.filter(f=>f.properties.Street===name);
          const selected=candidates.map(f=>{const c=f.geometry.type==='MultiLineString'?f.geometry.coordinates[0]:f.geometry.coordinates;const a=c[Math.floor(c.length/2)];return a;}).filter(a=>a[1]>40.741&&a[1]<40.752&&a[0]>-74.01&&a[0]<-73.995).sort((a,b)=>Math.abs(a[0]+74.003)+Math.abs(a[1]-40.746)-Math.abs(b[0]+74.003)-Math.abs(b[1]-40.746));
          if(selected[0]){const el=document.createElement('span');el.className='geo-street chelsea-street';el.textContent=name.replace(' STREET',' ST').replace(' AVENUE',' AVE');el.hidden=true;chelseaStreets.push(new MapLibrary.Marker({element:el}).setLngLat(selected[0]).addTo(map));}
        }
        routeCoordinates=lomex.geometry.coordinates;
        cumulative=[0];for(let i=1;i<routeCoordinates.length;i++){
          const a=routeCoordinates[i-1],b=routeCoordinates[i];
          routeLength+=Math.hypot((b[0]-a[0])*Math.cos(40.72*Math.PI/180),b[1]-a[1]);cumulative.push(routeLength);
        }
        map.addSource('proposal',{type:'geojson',data:lomex});
        map.addSource('proposal-head',{type:'geojson',data:empty});
        map.addLayer({id:'lomex',type:'line',source:'proposal',layout:{visibility:'none','line-cap':'round'},paint:{'line-color':'#f050b2','line-width':7,'line-dasharray':[3,2]}});
        map.addLayer({id:'lomex-head',type:'circle',source:'proposal-head',layout:{visibility:'none'},paint:{'circle-radius':7,'circle-color':'#f050b2','circle-stroke-color':'#ffffff','circle-stroke-width':2}});
        for(const [name,coords,cls] of [['SOHO',[-74.0015,40.725],'geo-soho'],['HOUSTON STREET',[-74.0005,40.728],'geo-street'],['BROADWAY',[-73.997,40.7245],'geo-street'],['CANAL STREET',[-74.003,40.719],'geo-street']]){const label=document.createElement('span');label.className=cls;label.textContent=name;labels.push(new MapLibrary.Marker({element:label}).setLngLat(coords).addTo(map));}
        let popup;
        map.on('click','borough-land',e=>{const feature=e.features?.[0];if(!feature)return;popup?.remove();const card=document.createElement('div');const name=feature.properties.name||feature.properties.BoroName||feature.properties.borough||'NYC land boundary';card.textContent=String(name)+' · geographic reference, not historical zoning';popup=new MapLibrary.Popup({maxWidth:'280px'}).setLngLat(e.lngLat).setDOMContent(card).addTo(map);});
        map.__fullProposal=lomex;
        migration=await galleryMigration(map,MapLibrary,node);
        ready=true;node.classList.add('loaded');document.querySelector('.map-viewport').classList.add('live-map');status.hidden=true;document.documentElement.dataset.mapReady='true';chapter(active);
      }catch(error){status.textContent='Interactive sources unavailable — showing the local vector map.';console.error(error);map.remove();}
    });
    map.on('error',e=>{console.error(e.error);if(!ready)status.textContent='Map could not initialize — local vector view remains available.';});
    return {goToChapter:chapter,zoomIn:()=>ready&&map.zoomIn({duration:reduce?0:300}),zoomOut:()=>ready&&map.zoomOut({duration:reduce?0:300}),reset:()=>chapter(active),isReady:()=>ready};
  } catch(error) {
    status.textContent='Interactive map unavailable — showing the local vector map.';
    console.error(error);
    return null;
  }
}
