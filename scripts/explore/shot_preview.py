import duckdb, sys, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, LogNorm, TwoSlopeNorm
from matplotlib.patches import Arc, Rectangle, Circle
r, out = sys.argv[1], sys.argv[2]
df = duckdb.connect().execute(f"""select coordinate_x_raw x, coordinate_y_raw y, scoring_play::int made, text
 from '{r}/play_by_play.parquet' where season=2026 and shooting_play and coordinate_x is not null
 and type_text not like '%FreeThrow%' and coordinate_y_raw <= 40""").fetchdf()
avg = df.made.mean()
seq = LinearSegmentedColormap.from_list("seq", ["#cce3fd","#84b9f3","#338ced","#1b64be","#0e3d7e"])
div = LinearSegmentedColormap.from_list("div", ["#1b64be","#84b9f3","#efefef","#f3a08a","#c0392b"])
R3 = 22.146  # NCAA 3pt radius (ft); hoop at (25,0), baseline at y=-5.25
def court(ax):
    k = dict(color="#666", lw=1.2, fill=False)
    ax.add_patch(Rectangle((0,-5.25),50,45.25,**k)); ax.add_patch(Rectangle((19,-5.25),12,19,**k))
    ax.add_patch(Circle((25,0),0.75,**k)); ax.plot([22,28],[-1.25,-1.25],color="#666",lw=1.5)
    ax.add_patch(Arc((25,13.75),12,12,theta1=0,theta2=180,**k)); ax.add_patch(Arc((25,0),8,8,theta1=0,theta2=180,**k))
    cx = 21.65; cy = np.sqrt(R3**2-cx**2); ang = np.degrees(np.arctan2(cy,cx))
    ax.plot([25-cx,25-cx],[-5.25,cy],color="#666",lw=1.2); ax.plot([25+cx,25+cx],[-5.25,cy],color="#666",lw=1.2)
    ax.add_patch(Arc((25,0),2*R3,2*R3,theta1=ang,theta2=180-ang,**k))
    ax.set_xlim(-1,51); ax.set_ylim(-6,36); ax.set_aspect("equal"); ax.axis("off")
fig, axes = plt.subplots(1,2,figsize=(14,7.6),facecolor="white")
a=axes[0]; hb=a.hexbin(df.x,df.y,gridsize=(25,20),extent=(0,50,-5.25,40),cmap=seq,norm=LogNorm(),mincnt=50,linewidths=0.4,edgecolors="white")
court(a); a.set_title(f"WHERE they shoot\n{len(df):,} field-goal attempts, 2025–26",fontsize=13,color="#222")
fig.colorbar(hb,ax=a,shrink=0.6,label="Attempts per hex (log scale)")
a=axes[1]; hb2=a.hexbin(df.x,df.y,C=df.made,reduce_C_function=np.mean,gridsize=(25,20),extent=(0,50,-5.25,40),
   cmap=div,norm=TwoSlopeNorm(vcenter=avg,vmin=0.25,vmax=0.60),mincnt=200,linewidths=0.4,edgecolors="white")
court(a); a.set_title(f"WHERE they score\nFG% per hex (gray = national average {avg:.1%})",fontsize=13,color="#222")
fig.colorbar(hb2,ax=a,shrink=0.6,label="Field-goal % (hexes with 200+ attempts)")
fig.text(0.5,0.02,"Source: NCAA Women's Basketball Data Files 2026 (ESPN via SportsDataverse). Preview draft.",ha="center",color="#666",fontsize=9)
plt.savefig(out,dpi=130,bbox_inches="tight")
# zone summary
d = np.hypot(df.x-25, df.y)
corner = (np.abs(df.x-25)>=21.65)&(df.y<=8.6)
zone = np.select([d<4, d<10, (d>=R3)|corner], ["Rim (<4 ft)","Short (4-10 ft)","Three"], "Mid-range (10 ft-arc)")
s = df.assign(zone=zone).groupby("zone").made.agg(["count","mean"]); s["share"]=s["count"]/len(df); s["pts_per_shot"]=s["mean"]*np.where(s.index=="Three",3,2)
print(s.round(3).sort_values("share",ascending=False).to_string())
