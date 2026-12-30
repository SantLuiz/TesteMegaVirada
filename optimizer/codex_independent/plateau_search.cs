using System;
using System.IO;
using System.Numerics;
using System.Collections.Generic;
public static class PlateauSearch {
 static int[][] A;static int[] P=new int[3600],T=new int[216000],F=new int[60];
 static ulong[] bad=new ulong[3600],zeros=new ulong[60];static int[] chosen=new int[6],bestRow;static int E,limit; static long nodes;
 static Random rng=new Random(467211);static List<int[]> found=new List<int[]>(); static int bestLoss=999999;static long neutral=0;
 static int PI(int a,int b){return Math.Min(a,b)*60+Math.Max(a,b);}
 static int TI(int a,int b,int c){int t;if(a>b){t=a;a=b;b=t;}if(b>c){t=b;b=c;c=t;}if(a>b){t=a;a=b;b=t;}return (a*60+b)*60+c;}
 static void Ch(int[] a,int d){foreach(int x in a)F[x]+=d;for(int i=0;i<6;i++)for(int j=i+1;j<6;j++){int p=PI(a[i],a[j]);int n=P[p];E+=d>0?n:1-n;P[p]+=d;for(int k=j+1;k<6;k++)T[TI(a[i],a[j],a[k])]+=d;}}
 static void Build(){Array.Clear(bad,0,bad.Length);Array.Clear(zeros,0,zeros.Length);for(int i=0;i<60;i++)for(int j=i+1;j<60;j++){if(P[PI(i,j)]==0){zeros[i]|=1UL<<j;zeros[j]|=1UL<<i;}for(int k=j+1;k<60;k++)if(T[TI(i,j,k)]!=0){bad[PI(i,j)]|=1UL<<k;bad[PI(i,k)]|=1UL<<j;bad[PI(j,k)]|=1UL<<i;}}}
 static int W(int x,int d){int v=0;for(int i=0;i<d;i++)v+=P[PI(x,chosen[i])];return v;}
 static int Lower(ulong remaining,int need,int depth){Span<int> c=stackalloc int[20];Span<int> z=stackalloc int[60];c.Clear();z.Clear();for(ulong m=remaining;m!=0;m&=m-1){int x=BitOperations.TrailingZeroCount(m);int w=W(x,depth);c[Math.Min(w,19)]++;z[BitOperations.PopCount(zeros[x]&remaining)]++;}int lower=0,n=need;for(int i=0;i<c.Length&&n>0;i++){int take=Math.Min(c[i],n);lower+=i*take;n-=take;}if(n>0)return 999;int total=0;n=need;for(int i=z.Length-1;i>=0&&n>0;i--){int take=Math.Min(z[i],n);total+=take*Math.Min(i,need-1);n-=take;}return lower+Math.Max(0,need*(need-1)/2-total/2);}
 static void Dfs(ulong remaining,int depth,int cost){
  nodes++;int need=6-depth;if(need==0){if(cost<limit){limit=cost;bestRow=(int[])chosen.Clone();}return;}
  if(BitOperations.PopCount(remaining)<need||cost>=limit)return;
  if(cost+Lower(remaining,need,depth)>=limit)return;
  // Preserve ascending order; compatibility already accounts for previous chosen pairs.
  while(remaining!=0){int x=BitOperations.TrailingZeroCount(remaining);remaining&=remaining-1;
   if(BitOperations.PopCount(remaining)<need-1)return;int c=cost+W(x,depth);if(c>=limit)continue;ulong next=remaining;for(int j=0;j<depth;j++)next&=~bad[PI(x,chosen[j])];chosen[depth]=x;Dfs(next,depth+1,c);
  }
 }
 static void Collect(ulong remaining,int depth,int cost,int target){
  nodes++;int need=6-depth;if(need==0){if(cost<=target)found.Add((int[])chosen.Clone());return;}
  if(BitOperations.PopCount(remaining)<need||cost>target)return;
  if(cost+Lower(remaining,need,depth)>target)return;
  while(remaining!=0){int x=BitOperations.TrailingZeroCount(remaining);remaining&=remaining-1;if(BitOperations.PopCount(remaining)<need-1)return;int c=cost+W(x,depth);if(c>target)continue;ulong next=remaining;for(int j=0;j<depth;j++)next&=~bad[PI(x,chosen[j])];chosen[depth]=x;Collect(next,depth+1,c,target);}
 }
 static ulong Mask(int[] a){ulong m=0;foreach(int x in a)m|=1UL<<x;return m;}
 static ulong Mix(ulong z){unchecked{z=(z^(z>>30))*0xbf58476d1ce4e5b9UL;z=(z^(z>>27))*0x94d049bb133111ebUL;return z^(z>>31);}}
 static ulong Hash(int[][] a){ulong h=0;foreach(int[] b in a)h^=Mix(Mask(b));return h;}
 static int TripleCount(int[][] a){ulong[] m=Array.ConvertAll(a,Mask);int t=0;for(int i=0;i<126;i++)for(int j=0;j<i;j++){ulong q=m[i]&m[j];if(BitOperations.PopCount(q)!=2)continue;for(int k=0;k<j;k++){ulong u=m[i]&m[k],v=m[j]&m[k];if(BitOperations.PopCount(u)==2&&BitOperations.PopCount(v)==2&&(q&u)==0&&(q&v)==0&&(u&v)==0)t++;}}return t;}
 static void Rebuild(int[][] a){A=a;E=0;Array.Clear(P,0,P.Length);Array.Clear(T,0,T.Length);Array.Clear(F,0,F.Length);foreach(var v in A)Ch(v,1);} static void Save(string path){using(StreamWriter w=new StreamWriter(path)){foreach(int[] a in A){int[] v=(int[])a.Clone();Array.Sort(v);w.WriteLine(String.Join(",",Array.ConvertAll(v,x=>(x+1).ToString())));}}}
 public static void Run(string input,string output,int states){
  int[][] seed=Array.ConvertAll(File.ReadAllLines(input),l=>Array.ConvertAll(l.Split(','),s=>int.Parse(s)-1));Rebuild(seed);bestLoss=36*E-TripleCount(A);Save(output);Console.WriteLine("initial "+E+" loss "+bestLoss);
  List<int[][]> queue=new List<int[][]>();queue.Add(seed);HashSet<ulong> seen=new HashSet<ulong>();seen.Add(Hash(seed));int bestE=E;
  for(int st=0;st<states&&queue.Count>0;st++){int select=rng.Next(queue.Count);int[][] cur=queue[select];queue[select]=queue[queue.Count-1];queue.RemoveAt(queue.Count-1);Rebuild(cur);
   int[] order=new int[126];for(int i=0;i<126;i++)order[i]=i;for(int i=0;i<126;i++){int j=rng.Next(i,126),v=order[j];order[j]=order[i];order[i]=v;}
   bool improved=false;
   foreach(int row in order){int old=E;int[] a=A[row];Ch(a,-1);int target=old-E;found.Clear();Build();ulong mask=0;for(int i=0;i<60;i++)if(F[i]<15)mask|=1UL<<i;Collect(mask,0,0,target);
    foreach(int[] b in found){if(Mask(a)==Mask(b))continue;A[row]=b;Ch(b,1);int tw=TripleCount(A),loss=36*E-tw;
     if(loss<bestLoss){bestLoss=loss;bestE=E;Console.WriteLine("IMPROVED E="+E+" T="+tw+" loss="+loss+" state="+st+" nodes="+nodes);Save(output);if(E<old){queue.Clear();seen.Clear();improved=true;}}
     if(E<=bestE){ulong h=Hash(A);if(seen.Add(h)){queue.Add((int[][])A.Clone());neutral++;}}
     Ch(b,-1);A[row]=a;if(improved)break;
    }
    Ch(a,1);if(improved)break;
   }
   if(st%20==0)Console.WriteLine("states="+(st+1)+" queued="+queue.Count+" seen="+seen.Count+" nodes="+nodes+" neutral="+neutral+" best loss="+bestLoss);
  }
  Console.WriteLine("done loss="+bestLoss+" seen="+seen.Count+" pending="+queue.Count+" nodes="+nodes+" neutral="+neutral);
 }
}
