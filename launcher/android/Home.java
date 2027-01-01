package com.northbound.titan;
import android.app.*;
import android.content.*;
import android.content.pm.*;
import android.graphics.*;
import android.graphics.drawable.*;
import android.net.Uri;
import android.os.*;
import android.view.*;
import android.widget.*;
import java.util.*;

public class Home extends Activity {
 LinearLayout page;
 TextView ram,stream;
 int dp(int n){return Math.round(getResources().getDisplayMetrics().density*n);}
 TextView label(String t,int size,int color){
   TextView v=new TextView(this);
   v.setText(t); v.setTextSize(size); v.setTextColor(color);
   v.setPadding(0,dp(9),0,dp(9)); page.addView(v); return v;
 }
 TextView tile(String t,boolean main){
   TextView v=label(t,17,main?0xff092323:Color.WHITE);
   GradientDrawable d=new GradientDrawable();
   d.setCornerRadius(dp(14)); d.setColor(main?0xff68f1cb:0xff1a2436);
   v.setBackground(d); v.setPadding(dp(18),dp(17),dp(18),dp(17));
   ((LinearLayout.LayoutParams)v.getLayoutParams()).bottomMargin=dp(10);
   return v;
 }
 Intent moon(){return getPackageManager().getLaunchIntentForPackage("com.limelight");}
 void open(Intent intent){
   try{startActivity(intent);}catch(RuntimeException e){
     Toast.makeText(this,"Не вдалося відкрити застосунок",Toast.LENGTH_LONG).show();
   }
 }
 @Override public void onCreate(Bundle state){
   super.onCreate(state);
   ScrollView root=new ScrollView(this); root.setBackgroundColor(0xff0c1019);
   page=new LinearLayout(this); page.setOrientation(LinearLayout.VERTICAL);
   root.addView(page); setContentView(root);
   root.setOnApplyWindowInsetsListener((v,i)->{
     page.setPadding(dp(22)+i.getSystemWindowInsetLeft(),dp(24)+i.getSystemWindowInsetTop(),
       dp(22)+i.getSystemWindowInsetRight(),dp(22)+i.getSystemWindowInsetBottom());return i;
   });
   label("◢   NORTHBOUND    /    MOBILE",13,0xff68f1cb);
   label("TITAN X1",34,Color.WHITE).setTypeface(Typeface.DEFAULT_BOLD);
   ram=label("",14,0xffb7c8dd);
   label("Ігри з твого ПК",21,Color.WHITE);
   stream=tile("",true);
   stream.setOnClickListener(v->{
     Intent m=moon();
     open(m!=null?m:new Intent(Intent.ACTION_VIEW,Uri.parse("https://play.google.com/store/apps/details?id=com.limelight")));
   });
   label("1. Запусти Sunshine і TITAN на своєму ПК. Підключи пристрої до однієї домашньої мережі.\n\n2. Вибери ПК у Moonlight. Введи показаний PIN у Sunshine на ПК.\n\n3. Відкрий Desktop і вибери гру в TITAN. Комп’ютер має залишатися увімкненим.",16,0xffc7d7e8);
   tile("Інструкція Sunshine ↗",false).setOnClickListener(v->open(new Intent(Intent.ACTION_VIEW,Uri.parse("https://docs.lizardbyte.dev/projects/sunshine/master/md_docs_2getting__started.html"))));
   label("Локальні ігри Android",20,Color.WHITE);
   Intent games=new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER);
   PackageManager pm=getPackageManager();
   Set<String> seen=new HashSet<>();
   for(ResolveInfo r:pm.queryIntentActivities(games,0)){
     ApplicationInfo a=r.activityInfo.applicationInfo;
     if(a.category!=ApplicationInfo.CATEGORY_GAME || !seen.add(a.packageName)) continue;
     Intent launch=pm.getLaunchIntentForPackage(a.packageName);
     if(launch!=null)tile(r.loadLabel(pm).toString(),false).setOnClickListener(v->open(launch));
   }
   if(seen.isEmpty())label("Android не позначив доступні застосунки як ігри.",14,0xffb7c8dd);
 }
 @Override public void onResume(){
   super.onResume();
   stream.setText(moon()==null?"Отримати Moonlight у Google Play":"Відкрити Moonlight  ▶");
   ActivityManager.MemoryInfo m=new ActivityManager.MemoryInfo();
   getSystemService(ActivityManager.class).getMemoryInfo(m);
   ram.setText(String.format("%s   ·   RAM вільно %.1f / %.1f ГіБ",Build.MODEL,m.availMem/1073741824.,m.totalMem/1073741824.));
 }
}