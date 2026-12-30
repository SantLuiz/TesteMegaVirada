using System;
using System.Collections.Generic;
public class AuditFamily {
    public static int Distance(int a,int b){int d=Math.Abs(a-b);return Math.Min(d,61-d);}
    public static uint MaskAdd(uint mask,int n,int[] arr,int i){
      for(int j=0;j<i;j++){uint bit=1u<<(Distance(n,arr[j])-1); if((mask&bit)!=0) return UInt32.MaxValue; mask|=bit;}
      return mask;
    }
    static Dictionary<uint, int[]> seen=new Dictionary<uint,int[]>();
    static uint ALL=(1u<<30)-1;
    public static string result;
    static int nodes=0;
    static bool Search(int[] arr,int i,uint mask){
      if(i==6){
        nodes++;
        int[] other;
        if(seen.TryGetValue(ALL^mask,out other)){
             result=string.Join(",",arr)+"\n"+string.Join(",",other)+"\n"+nodes;return true;
        }
        if(!seen.ContainsKey(mask)) seen[mask]=(int[])arr.Clone();
        return false;
      }
      for(int n=arr[i-1]+1;n<=61-6+i;n++){
        uint nm=MaskAdd(mask,n,arr,i);
        if(nm==UInt32.MaxValue)continue;
        arr[i]=n;if(Search(arr,i+1,nm))return true;
      }
      return false;
    }
    public static string Run(){int[] arr=new int[6];Search(arr,1,0);return result??("none; leaves "+nodes+" masks "+seen.Count);}
}
