using System;
using System.IO;
using System.Collections.Generic;
public static class DesignOptimize {
 static Random rng = new Random(438337);
 const int N=60, B=126,K=6;
 static int[][] t = new int[B][];
 static int[] p = new int[N*N], q = new int[N*N*N];
 static int[][] best = new int[B][];
 static int Pair(int a,int b){return a<b?a*N+b:b*N+a;}
 static int Trip(int a,int b,int c){int z;if(a>b){z=a;a=b;b=z;}if(b>c){z=b;b=c;c=z;}if(a>b){z=a;a=b;b=z;}return (a*N+b)*N+c;}
 static int cost=0,bestcost=int.MaxValue;
 static int[] kp = new int[20], kq=new int[40], dp=new int[20], dq=new int[40]; 
 static int ip,iq;
 static void AddP(int id,int delta){kp[ip]=id;dp[ip++]=delta;}
 static void AddQ(int id,int delta){kq[iq]=id;dq[iq++]=delta;}
 static void Init(){
  int[] freq=new int[N];for(int a=0;a<N;a++)freq[a]=12+(a<36?1:0);
  for(int i=0;i<B;i++){t[i]=new int[K];for(int j=0;j<K;j++){int a;do{a=rng.Next(N);}while(freq[a]==0 || Array.IndexOf(t[i],a,0,j)>=0);t[i][j]=a;freq[a]--;if(i>=B-2){ // no special 
  }}}
 }
 static void InitSafe(){
  int[] all=new int[B*K];int h=0;for(int a=0;a<N;a++)for(int k=0;k<12+(a<36?1:0);k++)all[h++]=a;
  for(int k=0;k<all.Length;k++){int j=rng.Next(k,all.Length);int z=all[k];all[k]=all[j];all[j]=z;}
  for(int i=0;i<B;i++){t[i]=new int[K];Array.Copy(all,i*K,t[i],0,K);}
  for(int i=0;i<B;i++)for(int j=0;j<K;j++) if(Array.IndexOf(t[i],t[i][j],0,j)>=0){
    int u,v; do{u=rng.Next(B);v=rng.Next(K);}while(i==u||Array.IndexOf(t[u],t[i][j])>=0||Array.IndexOf(t[i],t[u][v])>=0);
    int z=t[i][j];t[i][j]=t[u][v];t[u][v]=z;
  }
  Array.Clear(p,0,p.Length);Array.Clear(q,0,q.Length);cost=0;
  for(int i=0;i<B;i++)for(int j=0;j<K;j++)for(int k=j+1;k<K;k++){cost+=p[Pair(t[i][j],t[i][k])]++;for(int l=k+1;l<K;l++)cost+=10*q[Trip(t[i][j],t[i][k],t[i][l])]++;}
 }
 static void Save(string path){
  using(StreamWriter w=new StreamWriter(path)){w.WriteLine("n1,n2,n3,n4,n5,n6"); for(int i=0;i<B;i++){int[] r=(int[])best[i].Clone();Array.Sort(r);for(int k=0;k<K;k++){if(k>0)w.Write(",");w.Write(r[k]+1);}w.WriteLine();}}
 }
 static void Best(string path){if(cost>=bestcost)return;bestcost=cost;for(int i=0;i<B;i++)best[i]=(int[])t[i].Clone();Save(path);if(bestcost%10==0 || bestcost<165)Console.WriteLine("best "+bestcost);}
 public static void Run(int iterations, string path){
  InitSafe();
  Best(path);
  for(int it=0;it<iterations;it++){
   int i=rng.Next(B),j=rng.Next(B);if(i==j)continue;
   int a=rng.Next(K),b=rng.Next(K),x=t[i][a],y=t[j][b];
   if(x==y||Array.IndexOf(t[i],y)>=0||Array.IndexOf(t[j],x)>=0)continue;
   ip=0;iq=0;
   for(int z=0;z<K;z++){
    if(z!=a){int zz=t[i][z];AddP(Pair(x,zz),-1);AddP(Pair(y,zz),1);for(int w=z+1;w<K;w++)if(w!=a){AddQ(Trip(x,zz,t[i][w]),-1);AddQ(Trip(y,zz,t[i][w]),1);}}
    if(z!=b){int zz=t[j][z];AddP(Pair(y,zz),-1);AddP(Pair(x,zz),1);for(int w=z+1;w<K;w++)if(w!=b){AddQ(Trip(y,zz,t[j][w]),-1);AddQ(Trip(x,zz,t[j][w]),1);}}
   }
   int d=0;
   for(int l=0;l<ip;l++){int c=p[kp[l]];d+=dp[l]>0?c:1-c;p[kp[l]]+=dp[l];}
   for(int l=0;l<iq;l++){int c=q[kq[l]];d+=10*(dq[l]>0?c:1-c);q[kq[l]]+=dq[l];}
   double progress=(it%10000000)/10000000.0;
   double temp=1.25*Math.Pow(.14,progress);
   if(d<=0||rng.NextDouble()<Math.Exp(-d/temp)){
     t[i][a]=y;t[j][b]=x;cost+=d;Best(path);
   }else{for(int l=0;l<ip;l++)p[kp[l]]-=dp[l];for(int l=0;l<iq;l++)q[kq[l]]-=dq[l];}
  }
  Console.WriteLine("Final best: "+bestcost);
 }
}
