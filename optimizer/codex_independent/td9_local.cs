using System;
using System.IO;
using System.Collections.Generic;
public static class TD9Local {
 static Random rng = new Random(834126);
 static int[][] A;static int[] P=new int[225],T=new int[3375];static int e,tri,best=999;
 static int PI(int a,int b){return Math.Min(a,b)*15+Math.Max(a,b);}
 static int TI(int a,int b,int c){int x;if(a>b){x=a;a=b;b=x;}if(b>c){x=b;b=c;c=x;}if(a>b){x=a;a=b;b=x;}return (a*15+b)*15+c;}
 static void Ch(int[] a,int d){for(int i=0;i<6;i++)for(int j=i+1;j<6;j++){if(a[i]<9||a[j]<9){int p=PI(a[i],a[j]);int n=P[p];e+=d>0?n:1-n;P[p]+=d;}for(int k=j+1;k<6;k++){int p=TI(a[i],a[j],a[k]);int n=T[p];tri+=d>0?n:1-n;T[p]+=d;}}}
 static int ExtraPairRepeat(){int[] q=new int[36];int r=0;foreach(var a in A){int x=a[4]-9,y=a[5]-9,p=Math.Min(x,y)*6+Math.Max(x,y);r+=q[p]++;}return r;}
 static void Init(int m){A=new int[m][];Array.Clear(P,0,P.Length);Array.Clear(T,0,T.Length);e=tri=0;for(int i=0;i<m;i++){int[] a=new int[6];for(int j=0;j<6;j++){int x;do{x=j<4?rng.Next(9):9+rng.Next(6);}while(Array.IndexOf(a,x,0,j)>=0);a[j]=x;}A[i]=a;Ch(a,1);}}
 static void Output(string path){using(var w=new StreamWriter(path,true)){w.Write(e+","+tri);foreach(var a in A){var b=(int[])a.Clone();Array.Sort(b);foreach(int x in b)w.Write(","+x);}w.WriteLine();}}
 public static void Run(int m,int total,string path){
  int epoch=100000;Init(m);int score=e+50*tri;
  for(int it=0;it<total;it++){if(it%epoch==0){Init(m);score=e+50*tri;}int j=rng.Next(m),k=rng.Next(6),x=A[j][k],y=k<4?rng.Next(9):9+rng.Next(6);if(Array.IndexOf(A[j],y)>=0)continue;
   int old=e+50*tri;Ch(A[j],-1);A[j][k]=y;Ch(A[j],1);int s=e+50*tri;double temp=3.3*Math.Pow(.03,(double)(it%epoch)/epoch);
   if(s<=old||rng.NextDouble()<Math.Exp((old-s)/temp)){score=s;if(s<best){best=s;Console.WriteLine("m="+m+" best="+best+" e="+e+" tri="+tri+" it="+it);Output(path);}else if(s==best&&rng.Next(1000)==0)Output(path);}
   else{Ch(A[j],-1);A[j][k]=x;Ch(A[j],1);}
  }
  Console.WriteLine("done "+m+" "+best);
 }
}
