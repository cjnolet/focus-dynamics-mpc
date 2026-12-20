from pathlib import Path
import ast,json,math,struct,unittest,zlib
S=Path(__file__).resolve().parents[1]/'mpc/plugins/FOCUS Dynamics/skins'
def png_rows(path):
    b=path.read_bytes();assert b[:8]==bytes([137,80,78,71,13,10,26,10]);at=8;compressed=b''
    while at<len(b):
        n=struct.unpack_from('>I',b,at)[0];kind=b[at+4:at+8];data=b[at+8:at+8+n];at+=12+n
        if kind==b'IHDR':w,h,depth,colour,_,_,interlace=struct.unpack('>IIBBBBB',data);assert (depth,colour,interlace)==(8,6,0)
        if kind==b'IDAT':compressed+=data
    raw=zlib.decompress(compressed);rows=[];previous=bytes(w*4)
    for row in range(h):
        start=row*(w*4+1);method=raw[start];current=bytearray(raw[start+1:start+1+w*4])
        for i in range(w*4):
            a=current[i-4] if i>=4 else 0;c=previous[i-4] if i>=4 else 0;p=previous[i]
            if method==1:current[i]=(current[i]+a)&255
            elif method==2:current[i]=(current[i]+p)&255
            elif method==3:current[i]=(current[i]+(a+p)//2)&255
            elif method==4:
                q=a+p-c;dist=[abs(q-a),abs(q-p),abs(q-c)];predict=[a,p,c][dist.index(min(dist))];current[i]=(current[i]+predict)&255
            elif method!=0:raise AssertionError('unknown PNG filter')
        rows.append(bytes(current));previous=rows[-1]
    return w,h,rows
class PriorityGeometry(unittest.TestCase):
    def test_exact_xy_and_filmstrip_geometry(self):
        tree=json.loads((S/'TUI.json').read_text());top=tree['pageData']['tabs'][0]['componentDefinition']['componentsData']
        for prefix in ['Priority curve ','Inactive priority curve ']:
            nodes=[n for n in top if n['componentData']['name'].startswith(prefix)];self.assertEqual(len(nodes),184)
            for i,n in enumerate(nodes):
                self.assertEqual(n['bounds']['bounds'],f'{192+i*5} 144 5 180');d=n['componentData']['data'];self.assertEqual(d['numFrames'],241);self.assertEqual(d['handleName'],f'Parameter {15+i}')
        for name in ['Priority frequency / gain','Inactive priority frequency / gain']:
            n=next(n for n in top if n['componentData']['name']==name);self.assertEqual(n['bounds']['bounds'],'192 144 920 180');d=n['componentData']['data'];self.assertEqual((d['xPositionHandle'],d['yPositionHandle']),('Parameter 8','Parameter 5'))
        label=next(n for n in top if n['componentData']['name']=='Priority caption');self.assertEqual(label['componentData']['data']['text'],'Priority gain')
    def test_separate_dsp_target_and_gain_axes(self):
        tree=json.loads((S/'TUI.json').read_text());page=tree['pageData'];top=page['tabs'][0]['componentDefinition']['componentsData']
        by_name={n['componentData']['name']:n for n in top}
        definitions={d['key']:d['value'] for d in page['componentDefinitions']['localComponentDefinitions']}
        axis=by_name['DSP threshold axis'];self.assertEqual(axis['bounds']['bounds'],'142 132 42 204')
        definition=definitions[axis['componentData']['type']]
        self.assertEqual(definition['backgroundData']['unfocussed']['colour'],'ff111620')
        target_ticks=definition['componentsData']
        self.assertEqual(len(target_ticks),7)
        for target,gain,node in zip([48,32,16,0,-16,-32,-48],[18,12,6,0,-6,-12,-18],target_ticks):
            self.assertEqual(node['componentData']['name'],'DSP threshold level '+str(target))
            self.assertEqual(node['componentData']['data']['text'],f'{target:+d}' if target else '0')
            x,y,w,h=map(float,node['bounds']['bounds'].split())
            graph_y=144+(48-target)/96*180
            self.assertEqual(y+h/2+132,graph_y)
            right=by_name['Priority gain level '+str(gain)]
            self.assertEqual(right['componentData']['data']['text'],f'{gain:+d}' if gain else '0')
            rx,ry,rw,rh=map(float,right['bounds']['bounds'].split())
            self.assertEqual(ry+rh/2,graph_y);self.assertGreaterEqual(rx,1112);self.assertLessEqual(rx+rw,1144)
        self.assertEqual(by_name['DSP threshold caption']['componentData']['data']['text'],'DSP thresholds')
        self.assertEqual(by_name['Priority gain axis caption']['componentData']['data']['text'],'Priority gain')
        self.assertEqual(by_name['DSP target range caption']['componentData']['data']['text'],'Static targets; ±48 dB display limit')
    def test_generator_pixels_match_published_strips(self):
        # Run only the actual deterministic curve-generation block with a tiny
        # in-memory rectangle raster, avoiding Pillow and all unrelated artwork.
        case=self
        class Raster:
            def __init__(self,size):self.w,self.h=size;self.data=bytearray(self.w*self.h*4)
            def rectangle(self,bounds,fill):
                x0,y0,x1,y1=bounds;colour=bytes.fromhex(fill[1:])+bytes([255])
                for y in range(max(0,y0),min(self.h-1,y1)+1):
                    for x in range(max(0,x0),min(self.w-1,x1)+1):self.data[(y*self.w+x)*4:(y*self.w+x+1)*4]=colour
            def save(self,path):
                w,h,rows=png_rows(path);case.assertEqual((w,h),(self.w,self.h));case.assertEqual(b''.join(rows),bytes(self.data))
        class Image:
            @staticmethod
            def new(mode,size):case.assertEqual(mode,'RGBA');return Raster(size)
        class ImageDraw:
            @staticmethod
            def Draw(image):return image
        source=(S.parents[3]/'tools/build_onepage_skin.py').read_text();tree=ast.parse(source)
        blocks=[n for n in ast.walk(tree) if isinstance(n,ast.For) and isinstance(n.target,ast.Tuple) and any(isinstance(v,ast.Constant) and v.value=='onepage-curve.png' for v in ast.walk(n.iter))]
        self.assertEqual(len(blocks),1)
        exec(compile(ast.Module(body=blocks,type_ignores=[]),'<curve generator>','exec'),dict(Image=Image,ImageDraw=ImageDraw,out=S))
    def test_opaque_line_reaches_normalized_target_coordinate_within_one_pixel(self):
        for filename in ['onepage-curve.png','onepage-curve-inactive.png']:
            w,h,rows=png_rows(S/filename);self.assertEqual((w,h),(5,180*241))
            opaque=[]
            for f in range(241):
                ys=[y for y in range(180) if rows[f*180+y][3]];self.assertTrue(ys);self.assertTrue(all(rows[f*180+y][3]==rows[f*180+y][x*4+3] for y in range(180) for x in range(5)));opaque.append(ys)
            # Legacy monitor coordinates remain -18..18 while the line's
            # declared DSP scale is -48..48. Only normalized sprite geometry is
            # shared with the independent raw -18..18 gain-control XY marker.
            for tick in range(18001):
                normalized=tick/18000;frame=math.floor(normalized*240+.5);xy=(1-normalized)*180
                self.assertLessEqual(min(abs(y-xy) for y in opaque[frame]),1.000001)
            for target_db in [-48,-32,-16,0,16,32,48]:
                monitor_db=target_db*18/48;normalized=(monitor_db+18)/36
                frame=math.floor(normalized*240+.5);target_y=(48-target_db)/96*180
                self.assertLessEqual(min(abs(y-target_y) for y in opaque[frame]),1.000001)
if __name__=='__main__':unittest.main()
