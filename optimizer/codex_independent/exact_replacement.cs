using System;
using System.IO;
using System.Numerics;
using System.Collections.Generic;
public static class ExactReplacement {
 static int[][] A;static int[] P=new int[3600],T=new int[216000],F=new int[60];
 static ulong[] bad=new ulong[3600],zeros=new ulong[60];static int[] chosen=new int[6],bestRow;static int E,limit; static long nodes;
 static Random rng=new Random(536719);
 static int PI(int a,int b){return Math.Min(a,b)*60+Math.Max(a,b);}
 static int TI(int a,int b,int c){int t;if(a>b){t=a;a=b;b=t;}if(b>c){t=b;b=c;c=t;}if(a>b){t=a;a=b;b=t;}return (a*60+b)*60+c;}
 static void Ch(int[] a,int d){foreach(int x in a)F[x]+=d;for(int i=0;i<6;i++)for(int j=i+1;j<6;j++){int p=PI(a[i],a[j]);int n=P[p];E+=d>0?n:1-n;P[p]+=d;for(int k=j+1;k<6;k++)T[TI(a[i],a[j],a[k])]+=d;}}
 static void Build(){Array.Clear(bad,0,bad.Length);Array.Clear(zeros,0,zeros.Length);for(int i=0;i<60;i++)for(int j=i+1;j<60;j++){if(P[PI(i,j)]==0){zeros[i]|=1UL<<j;zeros[j]|=1UL<<i;}for(int k=j+1;k<60;k++)if(T[TI(i,j,k)]!=0){bad[PI(i,j)]|=1UL<<k;bad[PI(i,k)]|=1UL<<j;bad[PI(j,k)]|=1UL<<i;}}}
 static int W(int x,int d){int v=0;for(int i=0;i<d;i++)v+=P[PI(x,chosen[i])];return v;}
 static int Lower(ulong remaining,int need,int depth){int[] c=new int[20],z=new int[60];for(ulong m=remaining;m!=0;m&=m-1){int x=BitOperations.TrailingZeroCount(m);int w=W(x,depth);c[Math.Min(w,19)]++;z[BitOperations.PopCount(zeros[x]&remaining)]++;}int lower=0,n=need;for(int i=0;i<c.Length&&n>0;i++){int take=Math.Min(c[i],n);lower+=i*take;n-=take;}if(n>0)return 999;int total=0;n=need;for(int i=z.Length-1;i>=0&&n>0;i--){int take=Math.Min(z[i],n);total+=take*Math.Min(i,need-1);n-=take;}return lower+Math.Max(0,need*(need-1)/2-total/2);}
 static void Dfs(ulong remaining,int depth,int cost){
  nodes++;int need=6-depth;if(need==0){if(cost<limit){limit=cost;bestRow=(int[])chosen.Clone();}return;}
  if(BitOperations.PopCount(remaining)<need||cost>=limit)return;
  if(cost+Lower(remaining,need,depth)>=limit)return;
  // Preserve ascending order; compatibility already accounts for previous chosen pairs.
  while(remaining!=0){int x=BitOperations.TrailingZeroCount(remaining);remaining&=remaining-1;
   if(BitOperations.PopCount(remaining)<need-1)return;int c=cost+W(x,depth);if(c>=limit)continue;ulong next=remaining;for(int j=0;j<depth;j++)next&=~bad[PI(x,chosen[j])];chosen[depth]=x;Dfs(next,depth+1,c);
  }
 }
 static void Save(string path){using(StreamWriter w=new StreamWriter(path)){foreach(int[] a in A){int[] v=(int[])a.Clone();Array.Sort(v);w.WriteLine(String.Join(",",Array.ConvertAll(v,x=>(x+1).ToString())));}}}
 public static void Run(string input,string output,int passes){A=Array.ConvertAll(File.ReadAllLines(input),l=>Array.ConvertAll(l.Split(','),s=>int.Parse(s)-1));foreach(var a in A)Ch(a,1);Console.WriteLine("initial "+E);Save(output);
 for(int ep=0;ep<passes;ep++){int[] order=new int[126];for(int i=0;i<126;i++)order[i]=i;for(int i=0;i<126;i++){int j=rng.Next(i,126),v=order[j];order[j]=order[i];order[i]=v;}bool changed=false;
 foreach(int row in order){int before=E;int[] a=A[row];Ch(a,-1);limit=before-E;bestRow=null;if(limit>0){Build();ulong mask=0;for(int i=0;i<60;i++)if(F[i]<15)mask|=1UL<<i;Dfs(mask,0,0);}if(bestRow!=null){A[row]=bestRow;Ch(bestRow,1);changed=true;Console.WriteLine("improved "+E+" ep="+ep+" row="+row+" nodes="+nodes);Save(output);}else Ch(a,1);}
 Console.WriteLine("pass "+ep+" E="+E+" nodes="+nodes);if(!changed)break;
 }
 }
}
