exec(open(__file__.replace('sun-raster.py','whole-routes.py')).read().split('left=set(cs)')[0])
import shapely,zlib,struct
img=np.full((600,1200,3),255,dtype=np.uint8)
xx,yy=np.meshgrid(np.linspace(114,136,400),np.linspace(114,96,300))
for i,z in enumerate([.5,1.1,4,8,10.6,11.5]):
 tile=img[(i//3)*300:(i//3+1)*300,(i%3)*400:(i%3+1)*400];tile[shapely.contains_xy(solid(z-.001,z+.001),xx,yy)]=[130,130,130]
 for c,ss in cs.items():
  for l,h,p in ss:
   if l<=z<=h:tile[shapely.contains_xy(p,xx,yy)]=[[255,0,0],[0,0,255],[0,180,0]][c]
def chunk(k,d):return struct.pack('>I',len(d))+k+d+struct.pack('>I',zlib.crc32(k+d))
raw=b''.join(b'\0'+v.tobytes() for v in img);png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1200,600,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'');(R/'output/sun-raster.png').write_bytes(png)
