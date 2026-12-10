// Geographic positions come exclusively from audited Census geocoder responses.
export async function galleryMigration(map, gl, node){
 const response=await fetch('data/processed/map/gallery_migrations.json');if(!response.ok)throw Error('Missing gallery geocodes');const data=await response.json();
 const historical=await fetch('data/processed/map/historic_venues.json').then(r=>{if(!r.ok)throw Error('Missing historic venue data');return r.json();});
 const groups=new Map();for(const venue of historical.venues.filter(v=>v.coordinates)){const key=venue.coordinates.join(',');if(!groups.has(key))groups.set(key,[]);groups.get(key).push(venue);}
 const historicMarkers=[...groups.values()].map(group=>{const el=document.createElement('button');el.className='historic-gallery-marker'+(group.length>1?' multiple':'');el.dataset.venues=group.map(v=>v.source_row).join(',');el.setAttribute('aria-label',group.map(v=>v.name).join('; '));el.title=el.getAttribute('aria-label');if(group.length>1)el.textContent=group.length;
 const marker=new gl.Marker({element:el}).setLngLat(group[0].coordinates);el.addEventListener('click',()=>{const card=document.createElement('div');for(const v of group){const title=document.createElement('strong');title.textContent=v.name;const detail=document.createElement('p');detail.textContent=v.address+' — '+v.note;card.append(title,detail);}new gl.Popup({maxWidth:'360px'}).setLngLat(group[0].coordinates).setDOMContent(card).addTo(map);});return marker;});
 const reduce=()=>matchMedia('(prefers-reduced-motion: reduce)').matches;
 const markers=data.cases.map(c=>{const el=document.createElement('button');el.className='gallery-marker';el.setAttribute('aria-label',`${c.name}: ${c.origin.address} to ${c.destination.address}, ${c.year}`);el.title=el.getAttribute('aria-label');const marker=new gl.Marker({element:el}).setLngLat(c.origin.coordinates);el.addEventListener('click',()=>{const card=document.createElement('div');card.textContent=`${c.name} / ${c.year}: ${c.origin.address} → ${c.destination.address}. US Census address-range interpolation.`;new gl.Popup().setLngLat(marker.getLngLat()).setDOMContent(card).addTo(map);});return marker;});
 const chelseaLabel=document.createElement('span');chelseaLabel.className='geo-chelsea';chelseaLabel.textContent='CHELSEA';const chelsea=new gl.Marker({element:chelseaLabel}).setLngLat([-74.009,40.7518]);
 let frame=0,active=false,last=0;
 const era=document.getElementById('migration-era'),note=document.getElementById('migration-note'),addresses=document.getElementById('migration-addresses');
 function setAddresses(destination){addresses.replaceChildren();for(const c of data.cases){const row=document.createElement('div');row.textContent=`${destination?c.year+' / ':''}${c.name.toUpperCase()} / ${c[destination?'destination':'origin'].address.toUpperCase()}`;addresses.append(row);}}
 function stop(){active=false;cancelAnimationFrame(frame);markers.forEach(m=>m.remove());historicMarkers.forEach(m=>m.remove());chelsea.remove();node.dataset.migration='stopped';}
 function start(){stop();active=true;last=0;chelsea.addTo(map);historicMarkers.forEach(m=>m.addTo(map));node.dataset.historicVenueCount=historical.venues.filter(v=>v.coordinates).length;markers.forEach((m,i)=>m.setLngLat(data.cases[i].origin.coordinates));addresses.replaceChildren();map.getSource('proposal').setData(map.__fullProposal);map.setLayoutProperty('lomex','visibility','visible');map.setPaintProperty('lomex','line-opacity',1);
  const start=performance.now();let stage=-1;
  function tick(now){if(!active)return;const elapsed=reduce()?2600:Math.max(0,now-start);if(now-last<33){frame=requestAnimationFrame(tick);return;}last=now;
   const next=elapsed<450?0:elapsed<850?1:elapsed<1700?2:3;
   if(next!==stage){stage=next;node.dataset.migration=['removing-lomex','soho','paula-cooper-moving','sonnabend-moving'][stage];
    era.textContent=['1967 PROPOSAL → JULY 1969 RENUNCIATION','TIME JUMP / SOHO GALLERY DISTRICT / EARLY 1990s','DOCUMENTED RELOCATION / PAULA COOPER / 1996','DOCUMENTED RELOCATION / SONNABEND / 2000'][stage];
    note.textContent=stage===0?'The unbuilt corridor fades before the story advances.':'Decades later: two documented moves, not an immediate effect of the 1969 announcement.';
    if(stage===1||reduce()){markers.forEach(m=>m.addTo(map));setAddresses(false);}if(stage>=2){markers.forEach(m=>m.addTo(map));setAddresses(true);}}
   map.setPaintProperty('lomex','line-opacity',Math.max(0,1-elapsed/450));
   markers.forEach((marker,i)=>{const c=data.cases[i],progress=Math.max(0,Math.min(1,(elapsed-(i?1700:850))/800));const eased=progress*progress*(3-2*progress);const position=c.origin.coordinates.map((v,a)=>v+(c.destination.coordinates[a]-v)*eased);marker.setLngLat(position);marker.getElement().dataset.coordinates=JSON.stringify(position);});
   if(elapsed<2600)frame=requestAnimationFrame(tick);else{node.dataset.migration='complete';node.dataset.migrationElapsedMs=String(Math.round(now-start));era.textContent='LATER RELOCATIONS / 1996–2000';}
  }frame=requestAnimationFrame(tick);
 }
 return {start,stop,data,historical};
}
