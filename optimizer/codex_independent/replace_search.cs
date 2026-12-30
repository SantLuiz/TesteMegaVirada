using System;
using System.IO;
using System.Collections.Generic;
public static class ReplaceSearch {
 static int[][] A;static int[] P=new int[3600],T=new int[216000],F=new int[60];
 static Random r=new Random(342512);static int E;static int[][] bestA;static int best;
 static int PI(int a,int b){return Math.Min(a,b)*60+Math.Max(a,b);}
 static int TI(int a,int b,int c){int t;if(a>b){t=a;a=b;b=t;}if(b>c){t=b;b=c;c=t;}if(a>b){t=a;a=b;b=t;}return (a*60+b)*60+c;}
 static void Ch(int[] a,int d){foreach(int x in a)F[x]+=d;for(int i=0;i<6;i++)for(int j=i+1;j<6;j++){int p=PI(a[i],a[j]);int n=P[p];E+=d>0?n:1-n;P[p]+=d;for(int k=j+1;k<6;k++)T[TI(a[i],a[j],a[k])]+=d;}}
 static int Cost(int[] a){int c=0;for(int i=0;i<6;i++)for(int j=i+1;j<6;j++){c+=P[PI(a[i],a[j])];for(int k=j+1;k<6;k++)if(T[TI(a[i],a[j],a[k])]>0)return 999;}return c;}
 static int Fpen(int[] a){int c=0;foreach(int x in a)c+=Math.Max(0,F[x]-11)-Math.Max(0,12-F[x]);return c;}
 static int[] Greedy(int[] old,int trials){int[] winner=(int[])old.Clone();int wcost=Cost(winner),wfp=Fpen(winner);int[] v=new int[6];double[] scores=new double[60];for(int it=0;it<trials;it++){int n=0;v[n++]=r.Next(60);double temp=(it%3==0)?.18:.6;
   while(n<6){int best=-1;double bv=1e20;for(int x=0;x<60;x++){if(F[x]>=14)continue;bool ok=true;int z=0;for(int i=0;i<n&&ok;i++){if(v[i]==x){ok=false;break;}z+=P[PI(v[i],x)];for(int j=i+1;j<n;j++)if(T[TI(v[i],v[j],x)]>0){ok=false;break;}}if(!ok)continue;
      double q=z+.12*(F[x]-12)+temp*(-Math.Log(Math.Max(1e-12,r.NextDouble())));if(q<bv){bv=q;best=x;}}
    if(best<0)break;v[n++]=best;}
   if(n!=6)continue;int cost=Cost(v),fp=Fpen(v);if(cost<wcost||(cost==wcost&&fp<wfp)){winner=(int[])v.Clone();wcost=cost;wfp=fp;}
 }return winner;}
 static void Save(string p){using(StreamWriter w=new StreamWriter(p)){foreach(int[] v in A){int[] a=(int[])v.Clone();Array.Sort(a);w.WriteLine(String.Join(",",Array.ConvertAll(a,x=>(x+1).ToString())));}}}
 static int Disp(){int d=0;foreach(int n in F)d+=Math.Max(0,12-n)+Math.Max(0,n-13);return d;}
 public static void Run(string input,string output,int total){
  A=Array.ConvertAll(File.ReadAllLines(input),l=>Array.ConvertAll(l.Split(','),x=>int.Parse(x)-1));foreach(var a in A)Ch(a,1);best=E;bestA=Array.ConvertAll(A,x=>(int[])x.Clone());Save(output);Console.WriteLine("initial "+E);
  for(int it=0;it<total;it++){if(it%500==0&&it>0){Array.Clear(P,0,P.Length);Array.Clear(T,0,T.Length);Array.Clear(F,0,F.Length);E=0;A=Array.ConvertAll(bestA,x=>(int[])x.Clone());foreach(var a in A)Ch(a,1);}
    int k=r.Next(100)<65?1:2;int[] ix=new int[k];int[][] old=new int[k][];int e0=E,d0=Disp();
    for(int j=0;j<k;j++){int x;do{x=r.Next(126);}while(j>0&&ix[0]==x);ix[j]=x;old[j]=A[x];Ch(old[j],-1);}
    bool fail=false;for(int j=0;j<k;j++){int[] a=Greedy(old[j],15);if(Cost(a)>=999){fail=true;break;}Ch(a,1);A[ix[j]]=a;}
    if(fail){Array.Clear(P,0,P.Length);Array.Clear(T,0,T.Length);Array.Clear(F,0,F.Length);E=0;for(int j=0;j<k;j++)A[ix[j]]=old[j];foreach(var a in A)Ch(a,1);continue;}
    int d=E-e0;double score=d+.5*(Disp()-d0);double temp=.43+.3*(1-(it%500)/500.0);if(score>0&&r.NextDouble()>Math.Exp(-score/temp)){for(int j=0;j<k;j++)Ch(A[ix[j]],-1);for(int j=0;j<k;j++){A[ix[j]]=old[j];Ch(old[j],1);}}
    if(E<best){best=E;bestA=Array.ConvertAll(A,x=>(int[])x.Clone());Save(output);Console.WriteLine("best="+E+" dispersion="+Disp()+" it="+it);}
    if(it%500==499)Console.WriteLine("cycle="+it+" pair="+E+" best="+best);
  }
 }
}
