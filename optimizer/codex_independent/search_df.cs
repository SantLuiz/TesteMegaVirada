using System;
using System.Collections.Generic;
using System.IO;
public class MegaDf {
 static uint Mask(int[] a) {
   uint mask=0; for(int i=0;i<6;i++)for(int j=i+1;j<6;j++){
     int d=Math.Abs(a[i]-a[j]); if(d>30)d=61-d;
     uint bit=1u<<(d-1); if((mask & bit)!=0)return 0; mask|=bit;
   }return mask;
 }
 static int[] NewBlock(Random rng) {
   int[] a=new int[6]; for(int j=1;j<6;j++){
    int x; do{x=rng.Next(1,61);}while(Array.IndexOf(a,x)>=0); a[j]=x;
   } Array.Sort(a); return a;
 }
 static int Count(ulong x){int c=0;while(x!=0){x&=x-1;c++;}return c;}
 static ulong Bits(int[] a){ulong u=0;foreach(int v in a)u|=1UL<<v;return u;}
 static void Shuffle(int[] a,Random r){for(int i=a.Length-1;i>0;i--){int j=r.Next(i+1); int x=a[i];a[i]=a[j];a[j]=x;}}
 static bool PairUsed(int[] a, bool[,] used) {for(int i=0;i<a.Length;i++)for(int j=i+1;j<a.Length;j++)if(used[a[i],a[j]])return true;return false;}
 static void AddPairs(int[] a,bool[,] used){for(int i=0;i<a.Length;i++)for(int j=i+1;j<a.Length;j++)used[a[i],a[j]]=used[a[j],a[i]]=true;}
 public static void Main(string path) {
   Random rng=new Random(20261230); Dictionary<uint,int[]> masks=new Dictionary<uint,int[]>(); int[] A=null,B=null; uint full=(1u<<30)-1;
   for(int i=0;i<20000000;i++){
    int[] a=NewBlock(rng); uint m=Mask(a); if(m==0)continue; if(masks.TryGetValue(full^m,out A)){B=a;Console.WriteLine("Found DF i="+i+" masks="+masks.Count+" A="+String.Join(",",A)+" B="+String.Join(",",B));break;} if(!masks.ContainsKey(m))masks.Add(m,a);
   }
   if(A==null || B==null){Console.WriteLine("No family");return;}
   List<int[]> fullBlocks=new List<int[]>(), shortBlocks=new List<int[]>();
   foreach(int[] b in new int[][]{ A,B }) for(int s=0;s<61;s++){
     List<int> row=new List<int>();foreach(int x in b){int t=(x+s)%61; if(t<60)row.Add(t);}
     row.Sort(); if(row.Count==6)fullBlocks.Add(row.ToArray());else shortBlocks.Add(row.ToArray());
   }
   Console.WriteLine("full="+fullBlocks.Count+" short="+shortBlocks.Count);
   for(int trial=0;trial<100000;trial++){
     int[] p=new int[60];for(int i=0;i<60;i++)p[i]=i;Shuffle(p,rng);
     List<int[]> result=new List<int[]>(fullBlocks); bool[,] used=new bool[60,60]; bool good=true;
     for(int i=0;i<12;i++){
       int[] sb=shortBlocks[i];int extra=p[i];
       if(Array.IndexOf(sb,extra)>=0){good=false;break;}
       foreach(int x in sb){if(used[x,extra]){good=false;break;}used[x,extra]=used[extra,x]=true;}
       if(!good)break;
       int[] row=new int[6];Array.Copy(sb,row,5);row[5]=extra;Array.Sort(row);result.Add(row);
     }
     if(!good)continue;
     List<ulong> bitRows=new List<ulong>();foreach(int[] row in result)bitRows.Add(Bits(row));
     for(int k=0;k<4;k++){
       int[] row=new int[6];Array.Copy(p,12+6*k,row,0,6);Array.Sort(row);
       if(PairUsed(row,used)){good=false;break;}
       ulong bits=Bits(row);foreach(ulong z in bitRows)if(Count(z&bits)>2){good=false;break;}
       if(!good)break;
       AddPairs(row,used);result.Add(row);bitRows.Add(bits);
     }
     if(!good)continue;
     List<string> lines=new List<string>();lines.Add("n1,n2,n3,n4,n5,n6");foreach(int[] a in result){string[] v=new string[6];for(int j=0;j<6;j++)v[j]=(a[j]+1).ToString("D2");lines.Add(String.Join(",",v));}
     File.WriteAllLines(path,lines);Console.WriteLine("Success trial "+trial);return;
   }
 }
}
