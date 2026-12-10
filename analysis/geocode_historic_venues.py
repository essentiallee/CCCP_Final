"""Attach sourced historical addresses to Sasajima's 24-row venue register.

No present-day address is substituted for a missing historical address. Census
coordinates interpolate current street ranges; dates and venue identity come from
independent historical evidence. This is a multi-date inventory, not a census of
simultaneously open venues, and no migration is inferred from an opening address.
"""
import csv,json,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
ROOT=Path(__file__).resolve().parents[1]
# row: (historical address, geocoder address if street renamed, source, period/note)
ADDRESSES={
1:('141 Greene Street',None,'https://www.rauschenbergfoundation.org/sites/default/files/Hunter_finalRev.pdf','Oral-history editorial note identifies 141 Greene; first season 1968, conflicting with Sasajima 1965. Opening date unresolved.'),
2:('542 West Broadway','542 LaGuardia Place','https://www.aaa.si.edu/collections/park-place-gallery-art-research-inc-records-and-paula-cooper-gallery-records-13392','1965–1967. Historic West Broadway segment renamed LaGuardia Place; modern alias used to geocode.'),
3:('80 Wooster Street',None,'https://georgemaciunas.com/mr-fluxus/notes-on-soho-and-a-reminiscence-by-hollis-melton/','1967–1969 Cinematheque address; a roving program, not its only address.'),
4:('96 Prince Street',None,'https://www.si.edu/spotlight/paula-cooper','1968–1973 first gallery. Later migration begins at 155 Wooster, not here.'),
6:('465 West Broadway',None,'https://www.donahn.org/art-two-shows-south-of-houston-st/','September 30, 1972 review; later historical site, not claimed to be opening site.'),
7:('127 Greene Street',None,'https://avalancheindex.org/listing-max-hutchinson-gallery/','Fall 1970 advertisement. Sources disagree about 1968/1969 opening year.'),
8:('98 Greene Street',None,'https://www.aaa.si.edu/collections/holly-solomon-gallery-records-15859/series-11','1969–1973; normalize Green to Greene.'),
9:('93 Prince Street',None,'https://www.abebooks.com/art-prints/Vincent-Longo-1970-Vintage-Reese-Palley/30792848275/bd','1970 exhibition invitation, as described by archive dealer. Document description, not a new survey.'),
10:('542 LaGuardia Place',None,'https://rhinohornartists.wordpress.com/tag/peter-dean/page/2/','May 27, 1970 opening, supported by archived exhibition materials.'),
11:('453 West Broadway',None,'https://teses.usp.br/teses/disponiveis/102/102132/tde-01092021-105431/publico/DissCorrigidaGuilhermeCuoghi.pdf','May 11, 1970 New York Times photo caption reproduced on PDF p. 51.'),
12:('106 Prince Street',None,'https://princestreetgallery.com/wp-content/uploads/pdf/40thAnniversaryPSG_exhibitionCatalog.pdf','1971 exhibition poster, PDF p. 7. Not presumed to be the immediate pre-Chelsea address.'),
13:('456 West Broadway',None,'https://archive.studiointernational.com/SI1972/december/files/basic-html/page61.html','December 1972 contemporary directory. Distinguish West Broadway from Broadway.'),
14:('112 Greene Street',None,'https://whitecolumns.org/exhibitions/inaugural-group-show/','October–November 1970 inaugural show.'),
15:('420 West Broadway',None,'https://www.castelligallery.com/exhibitions/past/all/1971-1969','September 25–October 9, 1971 exhibition archive.'),
16:('420 West Broadway',None,'https://www.sonnabendcollectionfoundation.org/about-who-we-are','1971 SoHo location; documented Chelsea move in 2000.'),
17:('420 West Broadway',None,'https://www.arengario.it/opera/structures-wall-drawings-sol-lewitt/','September 25, 1971 invitation.'),
18:('127 Prince Street',None,'https://gallery400.uic.edu/wp-content/uploads/2021/01/FOOD_compressed.pdf','FOOD exhibition catalogue: restaurant and artist social infrastructure, not a commercial gallery.'),
20:('386 West Broadway',None,'https://marie-anne-kohl.de/','Historical inventory lists Poster Originals / Mark LV at 386 West Broadway from 1970; secondary historical inventory.'),
21:('464 West Broadway',None,'https://transcription.si.edu/projects/aaa/41917/AAA-AAA_leocast_3182316/view','Spectrum address appears in archival advertisement search; address accepted provisionally pending image-level confirmation.'),
22:('178 Prince Street',None,'https://www.theartistsgallerychelsea.org/p/contact.html','Ward-Nasse historical address; not a documented relocation to Chelsea. Date of specific occupancy requires further confirmation.'),
23:('55 Mercer Street',None,'https://www.aaa.si.edu/collections/55-mercer-artists-inc-records-13656/historical-note','Founded December 1969; third floor of 55 Mercer.'),
24:('59 Wooster Street',None,'https://www.donahn.org/art-two-shows-south-of-houston-st/','September 30, 1972 contemporary review reproduced by artist archive.'),
}

def main():
    rows=list(csv.DictReader((ROOT/'data/raw/SoHo_Early_Venues_Geocoding_Register.csv').open()))
    cache=ROOT/'data/raw/historic_venue_geocodes';cache.mkdir(exist_ok=True)
    def process(row):
        num=int(row['source_row']);result=dict(source_row=num,name=row['name_as_published'],opening_year_as_published=row['opening_year_as_published'],coordinates=None)
        if num not in ADDRESSES:
            if num==5:result.update(status='distributed-program',address='',source='https://whitecolumns.org/exhibitions/ten-downtown-ten-years/',note='Open-studio program across multiple artists spaces. No single gallery pin assigned.')
            else:result.update(status='unresolved',address='',source='Sasajima PDF p. 6 Table 2',note='Venue identity and historical address not yet resolved. No pin assigned.')
            return result
        address,alias,source,note=ADDRESSES[num];result.update(address=address,geocoder_address=alias or address,source=source,note=note)
        # Keep provisional addresses in the audit, but do not give them map pins.
        if num in (21,22):
            result.update(status='historical-date-review');return result
        target=cache/f'row-{num}.json'
        try:
            if not target.exists():
                url='https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?'+urlencode(dict(address=f'{alias or address}, New York, NY',benchmark='Public_AR_Current',format='json'))
                with urlopen(url,timeout=30) as response:raw=json.load(response)
                target.write_text(json.dumps(raw,indent=2))
            raw=json.loads(target.read_text());matches=raw['result']['addressMatches']
            if len(matches)!=1:result['status']='geocode-review';return result
            m=matches[0];x,y=m['coordinates']['x'],m['coordinates']['y']
            if not (-74.03<x<-73.97 and 40.70<y<40.75):result['status']='geocode-review';return result
            result.update(status='geocoded',coordinates=[x,y],matched_address=m['matchedAddress'],tiger_line=m['tigerLine'])
        except Exception as e:result.update(status='geocode-error',error=str(e))
        return result
    with ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(process,rows))
    output=dict(source='Sasajima, PDF p. 6, Table 2',source_rows=24,scope='Selected historical locations across different dates; not all open simultaneously',accuracy='US Census current street address-range interpolation; not rooftop or historical entrance survey',venues=results)
    (ROOT/'data/processed/map/historic_venues.json').write_text(json.dumps(output,indent=2)+'\n')
    print(json.dumps([{k:v for k,v in r.items() if k in ('source_row','name','status','coordinates')} for r in results],indent=2))
if __name__=='__main__':main()
