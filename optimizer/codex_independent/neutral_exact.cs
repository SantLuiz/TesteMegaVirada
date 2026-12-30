using System;
using System.IO;
using System.Numerics;
public static class NeutralExact {
 static int[][] A; static ulong[] masks=new ulong[126];static int[] P=new int[3600],T=new int[216000],F=new int[60]; static ulong[] bad=new ulong[3600],zeros=new ulong[60];static int[] chosen=new int[6], bestRow,neighbors=new int[126],wts=new int[60],counts=new int[20],degrees=new int[60];static int E,bestC,bestTri,limit,rowId,ties; static long nodes;static Random rng=new Random(98313727);static int bestGlobal=9999999;
 static int PI(int a,int b){return Math.Min(a,b)*60+Math.Max(a,b);}
 static int TI(int a,int b,int c){int t;if(a>b){t=a;a=b;b=t;}if(b>c){t=b;b=c;c=t;}if(a>b){t=a;a=b;b=t;}return (a*60+b)*60+c;}
 static ulong Mask(int[] a){ulong z=0;foreach(int x in a)z|=1UL<<x;return z;}
 static void Ch(int[] a,int d){foreach(int x in a)F[x]+=d;for(int i=0;i<6;i++)for(int j=i+1;j<6;j++){int p=PI(a[i],a[j]);int n=P[p];E+=d>0?n:1-n;P[p]+=d;for(int k=j+1;k<6;k++)T[TI(a[i],a[j],a[k])]+=d;}}
 static void Build(){Array.Clear(bad,0,bad.Length);Array.Clear(zeros,0,zeros.Length);for(int i=0;i<60;i++)for(int j=i+1;j<60;j++){if(P[PI(i,j)]==0){zeros[i]|=1UL<<j;zeros[j]|=1UL<<i;}for(int k=j+1;k<60;k++)if(T[TI(i,j,k)]!=0){bad[PI(i,j)]|=1UL<<k;bad[PI(i,k)]|=1UL<<j;bad[PI(j,k)]|=1UL<<i;}}}
 static int Tri(ulong m,int ignore){int n=0,c=0;for(int i=0;i<126;i++)if(i!=ignore && BitOperations.PopCount(m&masks[i])==2)neighbors[n++]=i;for(int a=0;a<n;a++)for(int b=a+1;b<n;b++){ulong x=masks[neighbors[a]],y=masks[neighbors[b]];if(BitOperations.PopCount(x&y)==2 && (m&x&y)==0)c++;}return c;}
 static int TotalTri(){int c=0;for(int i=0;i<126;i++)c+=Tri(masks[i],i);if(c%3!=0)throw new Exception("bad tri");return c/3;}
 static int Lower(ulong remaining,int need){Array.Clear(counts,0,20);Array.Clear(degrees,0,60);for(ulong m=remaining;m!=0;m&=m-1){int x=BitOperations.TrailingZeroCount(m);counts[Math.Min(wts[x],19)]++;degrees[BitOperations.PopCount(zeros[x]&remaining)]++;}int lower=0,n=need;for(int i=0;i<20&&n>0;i++){int take=Math.Min(counts[i],n);lower+=i*take;n-=take;}if(n>0)return 999;int total=0;n=need;for(int i=59;i>=0&&n>0;i--){int take=Math.Min(degrees[i],n);total+=take*Math.Min(i,need-1);n-=take;}return lower+Math.Max(0,need*(need-1)/2-total/2);}
 static void Dfs(ulong remaining,int depth,int cost,ulong msk){
  nodes++;int need=6-depth;
  if(need==0){int tr=Tri(msk,rowId);if(cost<bestC || (cost==bestC && tr>bestTri)){bestC=cost;bestTri=tr;ties=1;bestRow=(int[])chosen.Clone();}else if(cost==bestC&&tr==bestTri&&rng.Next(++ties)==0)bestRow=(int[])chosen.Clone();return;}
  if(BitOperations.PopCount(remaining)<need||cost>bestC||cost>limit)return;
  if(cost+Lower(remaining,need)>bestC)return;
  while(remaining!=0){int x=BitOperations.TrailingZeroCount(remaining);remaining&=remaining-1;if(BitOperations.PopCount(remaining)<need-1)return;int c=cost+wts[x];if(c>bestC)continue;ulong next=remaining;for(int j=0;j<depth;j++)next&=~bad[PI(x,chosen[j])];chosen[depth]=x;for(ulong m=next;m!=0;m&=m-1){int y=BitOperations.TrailingZeroCount(m);wts[y]+=P[PI(x,y)];} Dfs(next,depth+1,c,msk|(1UL<<x));for(ulong m=next;m!=0;m&=m-1){int y=BitOperations.TrailingZeroCount(m);wts[y]-=P[PI(x,y)];}}
 }
 static void Save(string path){using(var w=new StreamWriter(path)){foreach(var a in A){int[] v=(int[])a.Clone();Array.Sort(v);w.WriteLine(String.Join(",",Array.ConvertAll(v,x=>(x+1).ToString())));}}}
 public static void Run(string input,string output,int passes,int timeSeconds){
  A=Array.ConvertAll(File.ReadAllLines(input),l=>Array.ConvertAll(l.Split(','),s=>int.Parse(s)-1));for(int i=0;i<126;i++){Ch(A[i],1);masks[i]=Mask(A[i]);} int tri=TotalTri();bestGlobal=36*E-tri;Console.WriteLine("initial E="+E+" T="+tri);Save(output);DateTime stop=DateTime.UtcNow.AddSeconds(timeSeconds);
  int moved=0;
  for(int ep=0;ep<passes;ep++){int[] order=new int[126];for(int i=0;i<126;i++)order[i]=i;for(int i=0;i<126;i++){int j=rng.Next(i,126),v=order[j];order[j]=order[i];order[i]=v;}
   foreach(int row in order){if(DateTime.UtcNow>stop){Console.WriteLine("time limit; moves="+moved+" nodes="+nodes);return;}rowId=row;int before=E;ulong oldMask=masks[row];int oldTri=Tri(oldMask,row);int[] old=A[row];Ch(old,-1);limit=before-E;bestC=limit;bestTri=oldTri;bestRow=old;ties=1;Build();ulong msk=0;for(int i=0;i<60;i++)if(F[i]<15)msk|=1UL<<i;Array.Clear(wts,0,60);Dfs(msk,0,0,0);A[row]=bestRow;masks[row]=Mask(bestRow);Ch(bestRow,1);tri+=bestTri-oldTri;if(masks[row]!=oldMask)moved++;int loss=36*E-tri;if(loss<bestGlobal){bestGlobal=loss;Console.WriteLine("improved E="+E+" T="+tri+" loss="+loss+" ep="+ep+" nodes="+nodes+" row="+row);if(TotalTri()!=tri)throw new Exception("tri mismatch");Save(output);}
   }
   Console.WriteLine("pass "+ep+" E="+E+" T="+tri+" moves="+moved+" nodes="+nodes);
  }
 }
}
