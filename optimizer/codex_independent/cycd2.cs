using System;
using System.IO;
using System.Collections.Generic;
public static class CycDesign2 {
 static Dictionary<int,int[]> d=new Dictionary<int,int[]>(); static int target=(1<<30)-1;
 static int[] a=new int[6], masks=new int[6];static int total=0; static int[] sol,sol2;
 static bool Search(int depth,int prev,int mask,int odd){
  if(depth==6){
   
   
   
   if(!d.ContainsKey(mask))d.Add(mask,(int[])a.Clone());
   total++;return false;
  }
  for(int v=prev+1;v<60-(5-depth);v++){
   int m=mask,o=odd;bool ok=true;
   for(int j=0;j<depth;j++){int diff=v-a[j];diff=Math.Min(diff,60-diff);int b=1<<(diff-1);if((m&b)!=0){ok=false;break;}m|=b;o+=diff&1;}
   if(ok){a[depth]=v;if(Search(depth+1,v,m,o))return true;}
  }
  return false;
 }
 public static void Run(string path){
  Search(1,0,0,0); Console.WriteLine("Masks "+d.Count); int n=0; int[] miss= new int[]{10,12,15,20,6,5,4,3,2,1,7,8,9,11,13,14,16,17,18,19,21,22,23,24,25,26,27,28,29,30}; foreach(var kv in d){int m=kv.Key, c=target^m;foreach(int md in miss){int bit=1<<(md-1);if((c&bit)==0)continue;int s=m;while(s!=0){int b=s&-s;s-=b;int other=(c^bit)|b;int[] v;if(d.TryGetValue(other,out v)){if(n<10000){if(n==0){sol=kv.Value;sol2=v;}n++;using(StreamWriter w2=new StreamWriter(path,true)){w2.WriteLine(md+";"+string.Join(",",kv.Value)+";"+string.Join(",",v));}}}}}} Console.WriteLine("solutions "+n);return;
  
  
  
 }
}


