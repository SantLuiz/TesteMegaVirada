using System;
using System.IO;
using System.Numerics;
using System.Collections.Generic;
public static class ExactTripleTrade {
 static int[][] A;static ulong[] ms=new ulong[126];static int[] P=new int[3600],T=new int[216000],vs=new int[18],sel=new int[6],multi=new int[60],qRows=new int[3];static int[,] w=new int[18,18];static uint[,] bad=new uint[18,18];static int E,tri,n,limit;static ulong pool;static Random rng=new Random(1387733);static long nodes,tested,trades;static int bestLoss,bestE,bestT;static int[][] bestA;
 struct Cand{public ulong mask,code;public int cost,tri; public Cand(ulong m,ulong c,int v){mask=m;code=c;cost=v;tri=-1;}}
 static List<Cand> cs=new List<Cand>(500);static Dictionary<ulong,int> lookup=new Dictionary<ulong,int>(500);
 static int PI(int a,int b){return a<b?a*60+b:b*60+a;}
 static int TI(int a,int b,int c){int t;if(a>b){t=a;a=b;b=t;}if(b>c){t=b;b=c;c=t;}if(a>b){t=a;a=b;b=t;}return (a*60+b)*60+c;}
 static ulong Mask(int[] a){ulong z=0;foreach(int x in a)z|=1UL<<x;return z;}
 static void Ch(int[] a,int d){for(int i=0;i<6;i++)for(int j=i+1;j<6;j++){int p=PI(a[i],a[j]);int x=P[p];E+=d>0?x:1-x;P[p]+=d;for(int k=j+1;k<6;k++)T[TI(a[i],a[j],a[k])]+=d;}}
 static int[] neigh=new int[126];
 static int TriSingle(ulong m){int len=0,c=0;for(int i=0;i<126;i++)if(BitOperations.PopCount(m&ms[i])==2)neigh[len++]=i;for(int i=0;i<len;i++)for(int j=i+1;j<len;j++){ulong x=ms[neigh[i]],y=ms[neigh[j]];if(BitOperations.PopCount(x&y)==2 && (m&x&y)==0)c++;}return c;}
 static int TriPair(ulong a,ulong b){if(BitOperations.PopCount(a&b)!=2)return 0;int c=0;for(int i=0;i<126;i++){ulong x=ms[i];if((x&a&b)==0 && BitOperations.PopCount(x&a)==2 && BitOperations.PopCount(x&b)==2)c++;}return c;}
 static int TriTriple(ulong a,ulong b,ulong c){return (a&b&c)==0 && BitOperations.PopCount(a&b)==2 && BitOperations.PopCount(a&c)==2 && BitOperations.PopCount(b&c)==2?1:0;}
 static int TotalTri(){int z=0;for(int i=0;i<126;i++){ulong m=ms[i];ms[i]=0;z+=TriSingle(m);ms[i]=m;}return z/3;}
 static int Tri3(ulong a,ulong b,ulong c){return TriSingle(a)+TriSingle(b)+TriSingle(c)+TriPair(a,b)+TriPair(a,c)+TriPair(b,c)+TriTriple(a,b,c);}
 static int GetTri(int i){Cand c=cs[i];if(c.tri<0){c.tri=TriSingle(c.mask);cs[i]=c;}return c.tri;}
 static void BuildPool(int i,int j,int k){Array.Clear(multi,0,60);foreach(int x in A[i])multi[x]++;foreach(int x in A[j])multi[x]++;foreach(int x in A[k])multi[x]++;n=0;pool=0;for(int x=0;x<60;x++)if(multi[x]>0){vs[n]=x;pool|=(ulong)multi[x]<<(2*n);n++;}for(int a=0;a<n;a++)for(int b=a+1;b<n;b++){w[a,b]=w[b,a]=P[PI(vs[a],vs[b])];uint m=0;for(int c=0;c<n;c++)if(c!=a && c!=b && T[TI(vs[a],vs[b],vs[c])]>0)m|=1U<<c;bad[a,b]=bad[b,a]=m;}}
 static int[] hist=new int[20];
 static int Lower(uint rem,int need,int dep){Array.Clear(hist,0,20);for(uint m=rem;m!=0;m&=m-1){int x=BitOperations.TrailingZeroCount(m),v=0;for(int j=0;j<dep;j++)v+=w[x,sel[j]];hist[v]++;}int z=0;for(int i=0;i<20&&need>0;i++){int take=Math.Min(hist[i],need);z+=take*i;need-=take;}return z;}
 static void Dfs(uint rem,int dep,int cost,ulong mask,ulong code){nodes++;int need=6-dep;if(need==0){int id=cs.Count;cs.Add(new Cand(mask,code,cost));lookup[code]=id;return;}if(BitOperations.PopCount(rem)<need||cost>limit||cost+Lower(rem,need,dep)>limit)return;while(rem!=0){int x=BitOperations.TrailingZeroCount(rem);rem&=rem-1;if(BitOperations.PopCount(rem)<need-1)break;int v=cost;uint next=rem;for(int j=0;j<dep;j++){v+=w[x,sel[j]];next&=~bad[x,sel[j]];}if(v>limit)continue;sel[dep]=x;Dfs(next,dep+1,v,mask|(1UL<<vs[x]),code|(1UL<<(2*x)));}}
 static int[] AsRow(ulong m){int[] a=new int[6];int n=0;for(;m!=0;m&=m-1)a[n++]=BitOperations.TrailingZeroCount(m);return a;}
 static void Save(string path){using(var f=new StreamWriter(path))foreach(var a in A){int[] x=(int[])a.Clone();Array.Sort(x);f.WriteLine(String.Join(",",Array.ConvertAll(x,v=>(v+1).ToString())));}}
 static bool Trade(int i,int j,int k,int allowed){tested++;ulong x=ms[i],y=ms[j],z=ms[k];int oE=E;ms[i]=ms[j]=ms[k]=0;int oT=Tri3(x,y,z);Ch(A[i],-1);Ch(A[j],-1);Ch(A[k],-1);int removed=oE-E;limit=removed+allowed;BuildPool(i,j,k);cs.Clear();lookup.Clear();Dfs((1U<<n)-1,0,0,0,0);
  int best=36*removed-oT+36*allowed,ii=-1,jj=-1,kk=-1,ct=0,newT=oT;
  for(int a=0;a<cs.Count;a++){Cand ca=cs[a];for(int b=a+1;b<cs.Count;b++){Cand cb=cs[b];if(ca.cost+cb.cost>limit)continue;int t=BitOperations.PopCount(ca.mask&cb.mask);if(t>2)continue;ulong rem=pool-ca.code-cb.code;int c;if(!lookup.TryGetValue(rem,out c)||c<=b)continue;Cand cc=cs[c];int t1=BitOperations.PopCount(ca.mask&cc.mask),t2=BitOperations.PopCount(cb.mask&cc.mask);if(t1>2||t2>2)continue;int cost=ca.cost+cb.cost+cc.cost+(t==2?1:0)+(t1==2?1:0)+(t2==2?1:0);if(cost>limit || 36*cost>best+20)continue;int tr=GetTri(a)+GetTri(b)+GetTri(c)+TriPair(ca.mask,cb.mask)+TriPair(ca.mask,cc.mask)+TriPair(cb.mask,cc.mask)+TriTriple(ca.mask,cb.mask,cc.mask);int score=36*cost-tr;if(score<best){best=score;ii=a;jj=b;kk=c;ct=1;newT=tr;}else if(score==best&&rng.Next(++ct)==0){ii=a;jj=b;kk=c;newT=tr;}}}
  if(ii>=0){ulong aa=cs[ii].mask,bb=cs[jj].mask,cc=cs[kk].mask;bool same=(aa==x||aa==y||aa==z)&&(bb==x||bb==y||bb==z)&&(cc==x||cc==y||cc==z);if(!same){A[i]=AsRow(aa);A[j]=AsRow(bb);A[k]=AsRow(cc);ms[i]=aa;ms[j]=bb;ms[k]=cc;Ch(A[i],1);Ch(A[j],1);Ch(A[k],1);tri+=newT-oT;trades++;return true;}}
  ms[i]=x;ms[j]=y;ms[k]=z;Ch(A[i],1);Ch(A[j],1);Ch(A[k],1);return false;
 }
 static int RandomWith(int x){int n=0,i=-1;for(int k=0;k<126;k++)if((ms[k]&(1UL<<x))!=0 && rng.Next(++n)==0)i=k;return i;}
 static int WeightedRow(){int selected=rng.Next(126),best=-1;for(int i=0;i<4;i++){int k=rng.Next(126),s=0;int[] a=A[k];for(int p=0;p<6;p++)for(int q=p+1;q<6;q++)s+=P[PI(a[p],a[q])]-1;if(s>best){best=s;selected=k;}}return selected;}
 static void Restart(){A=Array.ConvertAll(bestA,a=>(int[])a.Clone());Array.Clear(P,0,P.Length);Array.Clear(T,0,T.Length);E=0;for(int i=0;i<126;i++){ms[i]=Mask(A[i]);Ch(A[i],1);}tri=TotalTri();}
 public static void Run(string input,string output,int timeSec){
 A=Array.ConvertAll(File.ReadAllLines(input),l=>Array.ConvertAll(l.Split(','),s=>int.Parse(s)-1));for(int i=0;i<126;i++){ms[i]=Mask(A[i]);Ch(A[i],1);}tri=TotalTri();bestLoss=36*E-tri;bestE=E;bestT=tri;bestA=Array.ConvertAll(A,a=>(int[])a.Clone());Save(output);Console.WriteLine("initial E="+E+" T="+tri);DateTime stop=DateTime.UtcNow.AddSeconds(timeSec);int it=0;
 while(DateTime.UtcNow<stop){it++;if(it%6000==0){Console.WriteLine("restart trial="+it+" E="+E+" T="+tri+" moves="+trades+" nodes="+nodes);Restart();}
  int i,j,k;if(rng.Next(3)!=0){int x,y,tries=0;do{x=rng.Next(60);y=rng.Next(60);}while((x==y || P[PI(x,y)]>0)&&++tries<300);if(x==y||P[PI(x,y)]>0)continue;i=RandomWith(x);j=RandomWith(y);if(i<0||j<0)continue;}else{i=WeightedRow();j=WeightedRow();}
  k=WeightedRow();if(i==j||i==k||j==k)continue;
  int allowed=0;if(it%6000>4500&&rng.Next(4)==0)allowed=1;
  Trade(i,j,k,allowed);int loss=36*E-tri;
  if(loss<bestLoss){bestLoss=loss;bestE=E;bestT=tri;bestA=Array.ConvertAll(A,a=>(int[])a.Clone());if(TotalTri()!=tri)throw new Exception("tri mismatch");Save(output);Console.WriteLine("IMPROVED E="+E+" T="+tri+" loss="+loss+" trial="+it);}
 }
 Console.WriteLine("finished E="+E+" T="+tri+" best="+bestE+"/"+bestT+" trials="+tested+" trades="+trades+" nodes="+nodes);
 }
}
