using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media.Imaging;
using System.Text.RegularExpressions;
using Microsoft.Win32;
using System.Diagnostics;
using System.Web.Script.Serialization;
using Microsoft.VisualBasic.FileIO;

partial class Titan {
 static IEnumerable<string> Paths(string steam,string epic){
   var roots=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
   if(!String.IsNullOrEmpty(steam)){
     roots.Add(steam);
     string cfg=Path.Combine(steam,"steamapps","libraryfolders.vdf");
     if(File.Exists(cfg))foreach(string line in File.ReadLines(cfg)){
       var m=Regex.Match(line,"^\\s*\"path\"\\s*\"([A-Za-z]:[^\"]+)\"");
       if(m.Success)roots.Add(m.Groups[1].Value.Replace(@"\\",@"\"));
     }
   }
   foreach(string root in roots){
     string common=Path.Combine(root,"steamapps","common");
     if(Directory.Exists(common))foreach(string d in Directory.GetDirectories(common))yield return d;
   }
   if(Directory.Exists(epic))foreach(string file in Directory.GetFiles(epic,"*.item")){
     string loc=null;
     try{
       var data=new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(File.ReadAllText(file));
       loc=data["InstallLocation"] as string;
     }catch(Exception){continue;}
     if(loc!=null && Regex.IsMatch(loc,@"^[A-Za-z]:\\") && Directory.Exists(loc))yield return loc;
   }
 }
 static string Metrics(string path){
   var frames=new List<double>();
   using(var csv=new TextFieldParser(path)){
     csv.SetDelimiters(",");
     int col=Array.IndexOf(csv.ReadFields(),"FrameTime");
     if(col<0)throw new FormatException("Потрібен CSV Unreal з колонкою FrameTime");
     while(!csv.EndOfData){
       var row=csv.ReadFields();
       if(row[0].StartsWith("[") || (row.Length>col && row[col]=="FrameTime"))continue;
       double ms;
       if(row.Length<=col || !Double.TryParse(row[col],System.Globalization.NumberStyles.Float,System.Globalization.CultureInfo.InvariantCulture,out ms) || !(ms>0) || Double.IsInfinity(ms))throw new FormatException("Некоректний час кадру");
       frames.Add(ms);
     }
   }
   if(frames.Count<60)throw new FormatException("Потрібно від 60 кадрів");
   frames.Sort();
   return String.Format("Кадрів: {0}\nСередній FPS: {1:F1}\nP99: {2:F2} мс\nПонад 16,67 мс: {3}",frames.Count,1000/frames.Average(),frames[(int)Math.Ceiling(.99*frames.Count)-1],frames.Count(t=>t>1000.0/60));
 }
 string Art(){
   using(var hash=System.Security.Cryptography.SHA256.Create())
     return Path.Combine(folder,BitConverter.ToString(hash.ComputeHash(System.Text.Encoding.UTF8.GetBytes(Selected)))+".art");
 }
 void Cover(){
   var cover=Get<Image>("Cover");
   cover.Source=null;
   if(Selected==null || !File.Exists(Art()))return;
   try{
     var b=new BitmapImage();
     using(var f=File.OpenRead(Art())){
       b.BeginInit();b.CacheOption=BitmapCacheOption.OnLoad;b.DecodePixelWidth=160;b.StreamSource=f;b.EndInit();
     }
     cover.Source=b;
   }catch(Exception){Status("Не вдалося прочитати обкладинку");}
 }
 void Extras(){
   Get<Button>("Stream").Click+=(s,e)=>MessageBox.Show(w,"Запусти Sunshine на цьому ПК. У Moonlight на телефоні вибери цей ПК. Введи PIN у Sunshine на вкладці PIN, потім відкрий Desktop на телефоні. Використовуй власну домашню мережу.","TITAN • Трансляція");
   Get<Button>("Report").Click+=(s,e)=>Guard(delegate{
     var d=new OpenFileDialog{Filter="Unreal CSV|*.csv"};
     if(d.ShowDialog(w)==true)MessageBox.Show(w,Metrics(d.FileName),"TITAN LOCAL");
   });
   Get<Button>("Art").Click+=(s,e)=>Guard(delegate{
     var d=new OpenFileDialog{Filter="PNG / JPEG|*.png;*.jpg;*.jpeg"};
     if(Selected!=null && d.ShowDialog(w)==true){File.Copy(d.FileName,Art(),true);Cover();}
   });
   Get<Button>("Scan").Click+=(s,e)=>Guard(delegate{
     var menu=new ContextMenu();
     var steam=Registry.GetValue(@"HKEY_CURRENT_USER\Software\Valve\Steam","SteamPath",null) as string;
     var epic=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.CommonApplicationData),@"Epic\EpicGamesLauncher\Data\Manifests");
     foreach(string dir in Paths(steam,epic).Distinct(StringComparer.OrdinalIgnoreCase)){
       var item=new MenuItem{Header=Path.GetFileName(dir),ToolTip=dir};
       item.Click+=(sender,ev)=>Guard(delegate{
         var d=new OpenFileDialog{InitialDirectory=dir,Filter="Програми|*.exe"};
         if(d.ShowDialog(w)==true)Add(d.FileName);
       });
       menu.Items.Add(item);
     }
     if(menu.Items.Count==0)Status("Папок Steam або Epic не знайдено. Додай .exe вручну.");
     else menu.IsOpen=true;
   });
 }
 void ExtraTests(){
   var common=Path.Combine(folder,@"steamapps\common\Test");
   Directory.CreateDirectory(common);
   File.WriteAllText(Path.Combine(folder,"test.item"),new JavaScriptSerializer().Serialize(new { InstallLocation=folder }));
   if(Paths(folder,folder).Count()!=2)throw new Exception("scan");
   var csv=Path.Combine(folder,"test.csv");
   File.WriteAllLines(csv,new[]{"Events,FrameTime"}.Concat(Enumerable.Repeat("\"a,b\",10",60)));
   if(!Metrics(csv).Contains("100"))throw new Exception("metrics");
 }
}