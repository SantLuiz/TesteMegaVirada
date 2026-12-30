using System;
using System.Collections.Generic;
using System.IO;
public class MegaAnneal {
 static Random r=new Random(20261230);
 static int[,] p=new int[60,60];
 static int[,,] t=new int[60,60,60];
 static int[][] a;
 static int pair, triple;
 static int PC(int x,int y,int change) { int c=p[x,y];p[x,y]=p[y,x]=c+change;return change>0?c:1-c; }
 static int TC(int x,int y,int z,int change) { if(x>y){int tmp=x;x=y;y=tmp;}if(y>z){int tmp=y;y=z;z=tmp;}if(x>y){int tmp=x;x=y;y=tmp;}int c=t[x,y,z];t[x,y,z]+=change;return change>0?c:1-c; }
 static void Adjust(int[] b,int k,int v,int delta){for(int i=0;i<6;i++){if(i==k)continue;pair+=PC(v,b[i],delta);for(int j=i+1;j<6;j++){if(j==k)continue;triple+=TC(v,b[i],b[j],delta);}}}
 static void Init(){pair=triple=0; Array.Clear(p,0,p.Length);Array.Clear(t,0,t.Length);
  foreach(int[] b in a)for(int i=0;i<6;i++)for(int j=i+1;j<6;j++){pair+=PC(b[i],b[j],1);for(int k=j+1;k<6;k++)triple+=TC(b[i],b[j],b[k],1);}
 }
 static void Swap(int i,int j,int k,int l){int[] b=a[i],c=a[j];int x=b[k],y=c[l];Adjust(b,k,x,-1);Adjust(c,l,y,-1);Adjust(b,k,y,1);Adjust(c,l,x,1);b[k]=y;c[l]=x;}
 static bool Has(int[] row,int x){for(int i=0;i<6;i++)if(row[i]==x)return true;return false;}
 static void Shuffle(int[] q){for(int i=q.Length-1;i>0;i--){int j=r.Next(i+1);int x=q[i];q[i]=q[j];q[j]=x;}}
 static uint Mask(int[] b){uint mask=0;for(int i=0;i<6;i++)for(int j=i+1;j<6;j++){int d=Math.Abs(b[i]-b[j]);if(d>30)d=61-d;uint bit=1u<<(d-1);if((mask&bit)!=0)return 0;mask|=bit;}return mask;}
 static int[] NewBlock(){int[] b=new int[6];for(int j=1;j<6;j++){int x;do{x=r.Next(1,61);}while(Array.IndexOf(b,x)>=0);b[j]=x;}Array.Sort(b);return b;}
 static int[][] Seed(){
  uint full=(1u<<30)-1; Dictionary<uint,int[]> masks=new Dictionary<uint,int[]>();int[] A=null,B=null;
  for(int i=0;i<2000000;i++){int[] b=NewBlock();uint m=Mask(b);if(m==0)continue;uint other=full^m;
  for(int x=0;x<30&&B==null;x++)if((other&(1u<<x))!=0)for(int y=0;y<30;y++)if((m&(1u<<y))!=0){if(masks.TryGetValue(other^(1u<<x)^(1u<<y),out A)){B=b;break;}}
  if(B!=null)break;if(!masks.ContainsKey(m))masks.Add(m,b);
  }
  List<int[]> rows=new List<int[]>(),shorts=new List<int[]>();foreach(int[] b in new int[][]{A,B})for(int sh=0;sh<61;sh++){List<int> row=new List<int>();foreach(int x in b){int y=(x+sh)%61;if(y<60)row.Add(y);}if(row.Count==6)rows.Add(row.ToArray());else shorts.Add(row.ToArray());}
  int[] perm=new int[60];for(int i=0;i<60;i++)perm[i]=i;bool ok=false;while(!ok){Shuffle(perm);ok=true;for(int i=0;i<12;i++)if(Array.IndexOf(shorts[i],perm[i])>=0){ok=false;break;}}
  for(int i=0;i<12;i++){int[] row=new int[6];Array.Copy(shorts[i],row,5);row[5]=perm[i];rows.Add(row);}
  for(int i=0;i<4;i++){int[] row=new int[6];Array.Copy(perm,12+6*i,row,0,6);rows.Add(row);}
  return rows.ToArray();
 }
 static void Output(string path,int[][] b){List<string> lines=new List<string>();lines.Add("n1,n2,n3,n4,n5,n6");foreach(int[] ar in b){int[] row=(int[])ar.Clone();Array.Sort(row);string[] v=new string[6];for(int j=0;j<6;j++)v[j]=(row[j]+1).ToString("D2");lines.Add(String.Join(",",v));}File.WriteAllLines(path,lines);}
 public static void Main(string path,int total){
  a=Seed();Init();Console.WriteLine("Init pair="+pair+" triple="+triple);
  int bestScore=int.MaxValue,bp=0,bt=0;int[][] best=null;
  int epoch=2000000;
  for(int it=0;it<total;it++){
    if(it%epoch==0&&best!=null){a=new int[126][];for(int z=0;z<126;z++)a[z]=(int[])best[z].Clone();Init();}
    double frac=(double)(it%epoch)/epoch;double temp=1.4*Math.Pow(0.09,frac);
    if(it<epoch)temp=1.8*Math.Pow(.06,frac);
    int i=r.Next(126),j=r.Next(126),k=r.Next(6),l=r.Next(6);if(i==j)continue;int x=a[i][k],y=a[j][l];if(x==y||Has(a[i],y)||Has(a[j],x))continue;
    int score=pair+11*triple;Swap(i,j,k,l);int newScore=pair+11*triple;int d=newScore-score;
    if(d>0 && r.NextDouble()>=Math.Exp(-d/temp)){Swap(i,j,k,l);continue;}
    if(newScore<bestScore){bestScore=newScore;bp=pair;bt=triple;best=new int[126][];for(int z=0;z<126;z++)best[z]=(int[])a[z].Clone();Output(path,best);if(it%100<10||bestScore<165)Console.WriteLine("i="+it+" best pair="+bp+" triple="+bt);if(pair==120&&triple==0)break;}
    if(it%500000==0)Console.WriteLine("Progress "+it+" current="+pair+"/"+triple+" best="+bp+"/"+bt);
  }
  Console.WriteLine("Final pair="+bp+" triple="+bt);
 }
}
