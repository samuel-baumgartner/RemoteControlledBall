exec(open(__file__.replace('sun-sections.py','whole-routes.py')).read().split('left=set(cs)')[0])
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
fig,axs=plt.subplots(2,3,figsize=(15,9))
for ax,z in zip(axs.flat,[.5,1.1,4,8,10.6,11.5]):
 p=solid(z-.001,z+.001)
 for q in a.polys(p):
  ax.fill(*np.array(q.exterior.coords).T,color='#777777')
  for ring in q.interiors:ax.fill(*np.array(ring.coords).T,color='white')
 for c,ss in cs.items():
  for l,h,q in ss:
   if l<=z<=h:
    for qq in a.polys(q):ax.fill(*np.array(qq.exterior.coords).T,color=['red','blue','green'][c])
 ax.set(xlim=(114,136),ylim=(96,114),title=f'Z={z}',aspect='equal');ax.grid()
fig.savefig(R/'output/sun-sections.png')
