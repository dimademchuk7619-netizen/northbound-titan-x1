using System;
using System.Linq;
using System.IO;
using System.Diagnostics;
using System.Management;
using System.Reflection;
using System.Threading;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Markup;
using System.Windows.Media.Animation;
using System.Windows.Threading;
using Microsoft.Win32;

partial class Titan {
 Window w;
 ListBox list;
 string folder=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Northbound","TitanX1");
 string FileName { get {return Path.Combine(folder,"library.txt");} }
 T Get<T>(string id) where T:class {return (T)w.FindName(id);}
 string Selected {get {return list.SelectedItem as string;}}
 void Status(string s){Get<TextBlock>("Status").Text=s;}
 static bool Allowed(string p){
   return !String.IsNullOrWhiteSpace(p) && p.Length>3 && Char.IsLetter(p[0]) &&
     p[1]==':' && p[2]=='\\' && !p.Substring(2).Contains(":") &&
     p.EndsWith(".exe",StringComparison.OrdinalIgnoreCase);
 }
 void Load(){
   list.Items.Clear();
   if(File.Exists(FileName)) foreach(string p in File.ReadAllLines(FileName))
     if(Allowed(p) && !list.Items.Contains(p)) list.Items.Add(p);
   list.SelectedIndex=list.Items.Count>0?0:-1;
   Show();
 }
 void Save(){
   Directory.CreateDirectory(folder);
   string tmp=FileName+".new";
   File.WriteAllLines(tmp,list.Items.Cast<string>());
   if(File.Exists(FileName)) File.Replace(tmp,FileName,null);
   else File.Move(tmp,FileName);
 }
 void Show(){
   string p=Selected;
   bool exists=p!=null && File.Exists(p);
   Get<Button>("Play").IsEnabled=exists;
   Get<Button>("Remove").IsEnabled=p!=null;
   Get<TextBlock>("TitleText").Text=p==null?"Додай першу гру":Path.GetFileNameWithoutExtension(p);
   Get<TextBlock>("Location").Text=p??"Вибери встановлену гру, Unreal Editor, Blender або іншу програму.";
   Get<TextBlock>("Location").ToolTip=p;
   Status(p!=null && !exists?"Файл не знайдено. Додай програму з її нового розташування.":"У бібліотеці: "+list.Items.Count);
   Get<Button>("Art").IsEnabled=p!=null;
   Cover();
   if(SystemParameters.ClientAreaAnimation)
     Get<StackPanel>("Details").BeginAnimation(UIElement.OpacityProperty,new DoubleAnimation(.4,1,TimeSpan.FromMilliseconds(180)));
 }
 void Add(string p){
   if(!Allowed(p) || !File.Exists(p)) throw new IOException("Вибери доступний локальний файл .exe");
   foreach(string item in list.Items) if(String.Equals(item,p,StringComparison.OrdinalIgnoreCase)){
     list.SelectedItem=item; Status("Уже є в бібліотеці"); return;
   }
   list.Items.Add(p); list.SelectedItem=p; Save();
 }
 void Remove(){
   int i=list.SelectedIndex;
   if(i<0)return;
   list.Items.RemoveAt(i); list.SelectedIndex=Math.Min(i,list.Items.Count-1); Show(); Save();
 }
 static Process Launch(string p){
   if(!Allowed(p)||!File.Exists(p))throw new FileNotFoundException("Програму не знайдено");
   return Process.Start(new ProcessStartInfo(p){UseShellExecute=false,WorkingDirectory=Path.GetDirectoryName(p)});
 }
 void Guard(Action a){
   try{a();}catch(Exception e){MessageBox.Show(w,e.Message,"TITAN X1");}
 }
 static string Names(string type){
   try{
     using(var q=new ManagementObjectSearcher("SELECT Name FROM "+type))
     using(var r=q.Get())return String.Join(" / ",r.Cast<ManagementObject>().Select(m=>Convert.ToString(m["Name"])));
   }catch{return "Немає даних";}
 }
 void Monitor(){
   string cpu=Names("Win32_Processor"),gpu=Names("Win32_VideoController");
   while(!w.Dispatcher.HasShutdownStarted){
     string ram="Немає даних",load="";
     double percent=0;
     try{
       using(var q=new ManagementObjectSearcher("SELECT TotalVisibleMemorySize,FreePhysicalMemory FROM Win32_OperatingSystem"))
       using(var r=q.Get())foreach(ManagementObject m in r){
         double total=Convert.ToDouble(m["TotalVisibleMemorySize"]),used=total-Convert.ToDouble(m["FreePhysicalMemory"]);
         if(total>0){percent=100*used/total;ram=String.Format("{0:F1} з {1:F1} ГіБ зайнято",used/1048576,total/1048576);}
       }
       using(var q=new ManagementObjectSearcher("SELECT PercentProcessorTime FROM Win32_PerfFormattedData_PerfOS_Processor WHERE Name='_Total'"))
       using(var r=q.Get())foreach(ManagementObject m in r)load="   ·   "+m["PercentProcessorTime"]+"%";
     }catch(ManagementException){}catch(System.Runtime.InteropServices.COMException){}catch(UnauthorizedAccessException){}
     try{w.Dispatcher.Invoke(new Action(delegate{
       Get<TextBlock>("Cpu").Text="CPU   ·   "+cpu+load;
       Get<TextBlock>("Gpu").Text="GPU   ·   "+gpu;
       Get<TextBlock>("Ram").Text="RAM   ·   "+ram;
       Get<ProgressBar>("Usage").Value=percent;
     }));}catch(OperationCanceledException){return;}
     Thread.Sleep(3000);
   }
 }
 void Init(){
   using(var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream("Main.xaml"))
     w=(Window)XamlReader.Load(stream);
   Extras();
   list=Get<ListBox>("Library");
   list.SelectionChanged+=(s,e)=>Show();
   Get<Button>("Add").Click+=(s,e)=>Guard(delegate{
     var d=new OpenFileDialog{Filter="Програми (*.exe)|*.exe",CheckFileExists=true};
     if(d.ShowDialog(w)==true)Add(d.FileName);
   });
   Get<Button>("Remove").Click+=(s,e)=>Guard(Remove);
   Get<Button>("Play").Click+=(s,e)=>Guard(delegate{
     using(var process=Launch(Selected)) Status("Запит на запуск надіслано");
   });
   w.Activated+=(s,e)=>Show();
   Load();
 }
 void Test(){
   folder=Path.Combine(Path.GetTempPath(),Guid.NewGuid().ToString());
   Init(); w.Show(); w.UpdateLayout();
   string p=Path.Combine(folder,"Test App.exe");
   Directory.CreateDirectory(folder);
   File.Copy(Path.Combine(Environment.SystemDirectory,"whoami.exe"),p);
   Add(p);Add(p);Load();
   if(list.Items.Count!=1 || !Get<Button>("Play").IsEnabled)throw new Exception("library");
   using(var child=Launch(p)) if(!child.WaitForExit(10000)||child.ExitCode!=0) throw new Exception("launch");
   Remove();Load();
   if(!File.Exists(p)||list.Items.Count!=0||Allowed("C:\\bad.cmd"))throw new Exception("remove");
   Add(p);File.Delete(p);Load();
   if(Get<Button>("Play").IsEnabled)throw new Exception("missing");
   ExtraTests();
   w.Close();Directory.Delete(folder,true);
 }
 [STAThread] static int Main(string[] args){
   bool test=args.Contains("--test");
   try{
     var app=new Application();
     var t=new Titan();
     if(test){t.Test();return 0;}
     using(var mutex=new Mutex(false,@"Local\NorthboundTitanLauncher")){
       if(!mutex.WaitOne(0))return 0;
       try{
         t.Init();
         new Thread(t.Monitor){IsBackground=true}.Start();
         return app.Run(t.w);
       }finally{mutex.ReleaseMutex();}
     }
   }catch(Exception e){
     if(test)File.WriteAllText("failure.txt",e.ToString());
     else MessageBox.Show(e.Message,"TITAN X1");
     return 1;
   }
 }
}