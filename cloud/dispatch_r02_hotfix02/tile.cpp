// NORTHBOUND Cloud Dispatch R02 HOTFIX02. CPU reference scene based on RayCore.
#include <algorithm>
#include <charconv>
#include <iostream>
#include <cmath>
#include <cstdio>
#include <string>

#include <vector>
using namespace std;
struct Vec {
    double x,y,z;
    Vec operator+(Vec b)const{return {x+b.x,y+b.y,z+b.z};}
    Vec operator-(Vec b)const{return {x-b.x,y-b.y,z-b.z};}
    Vec operator*(double k)const{return {x*k,y*k,z*k};}
    double dot(Vec b)const{return x*b.x+y*b.y+z*b.z;}
    Vec unit()const{return *this*(1/sqrt(dot(*this)));}
};
struct Ball {Vec c,color; double radius,metal;};
constexpr Ball balls[]={
    {{-1.65,.65,0},{.8,.15,.07},.65,.15},
    {{0,.8,-.5},{.75,.8,.9},.8,.85},
    {{1.3,.55,.2},{.08,.45,.8},.55,.15}
};
double hit(Vec o, Vec d, const Ball& b){
    Vec v=o-b.c;
    double a=v.dot(d);
    double distance2=v.dot(v);
    if(a>=0 && distance2>=b.radius*b.radius)return 1000;
    double q=a*a-distance2+b.radius*b.radius;
    if(q<0)return 1000;
    double r=sqrt(q);
    if(-a-r>.001)return -a-r;
    return -a+r>.001 ? -a+r : 1000;
}
Vec sampleRay(Vec o,Vec d,Vec light,int depth=0){
    double t=d.y<-.0001 ? -o.y/d.y : 1000;
    const Ball* obj=nullptr;
    if(!(d.y>=0 && o.y>1.6))for(const auto& b:balls){
        double s=hit(o,d,b);
        if(s<t){t=s;obj=&b;}
    }
    if(t>=1000)return Vec{.12,.18,.28}+Vec{.38,.52,.67}*clamp(d.y+.3,0.,1.);
    Vec p=o+d*t,n{0,1,0},color;
    double m=.2;
    if(obj){
        n=(p-obj->c).unit();color=obj->color;m=obj->metal;
    }else{
        double r2=p.x*p.x+p.z*p.z;
        double fade=r2<=64 ? 0 : r2>=576 ? 1 : (hypot(p.x,p.z)-8)/16;
        double v=.425+(((int(floor(p.x))+int(floor(p.z)))&1)?-.175:.175)*(1-fade);
        color={v,v,v};
    }
    p=p+n*.003;
    double l=max(0.,light.dot(n));
    if(l>0)for(const auto& b:balls){
        if(&b==obj)continue;
        Vec v=p-b.c;
        double a=v.dot(light);
        if(a<0 && a*a-v.dot(v)+b.radius*b.radius>=0){l=0;break;}
    }
    Vec direct=color*(.12+1.6*l);
    if(depth==2)return direct;
    return direct*(1-m)+sampleRay(p,d-n*(2*n.dot(d)),light,depth+1)*m;
}
int render(int h,int view,int start,int end,vector<unsigned char>& rgb){
    if((h!=360 && h!=720 && h!=1080) || (view!=0 && view!=1) ||
       start<0 || end>h || end<=start || end-start>180)return 2;
    int w=h*16/9;
    double offset=view*.42;
    Vec light=Vec{-.4+offset,1,.5}.unit();
    rgb.resize(w*(end-start)*3);
    for(int y=start;y<end;y++){
        for(int x=0;x<w;x++){
            Vec c{};
            for(double i:{.25,.75})for(double j:{.25,.75}){
                Vec dir{(2*(x+i)-w)/h-.32*offset,1-2*(y+j)/h-.42,-1.7};
                c=c+sampleRay({offset,2.1,5},dir.unit(),light)*.25;
            }
            int k=((y-start)*w+x)*3;
            for(double v:{c.x,c.y,c.z})rgb[k++]=lround(255*sqrt(v/(1+v)));
        }
    }
    if(fwrite(rgb.data(),1,rgb.size(),stdout)!=rgb.size())return 1;
    return fflush(stdout)==0 ? 0 : 1;
}
int main(int argc,char** argv){
    vector<unsigned char> rgb;
    if(argc==2 && string(argv[1])=="--stream"){
        int h,v,a,b;
        while(cin>>h){
            if(!(cin>>v>>a>>b))return 2;
            int rc=render(h,v,a,b,rgb);
            if(rc)return rc;
        }
        return cin.eof()?0:2;
    }
    if(argc!=5)return 2;
    int args[4];
    for(int i=0;i<4;i++){
        string value=argv[i+1];
        auto last=value.data()+value.size();
        auto parsed=from_chars(value.data(),last,args[i]);
        if(parsed.ec!=errc{} || parsed.ptr!=last)return 2;
    }
    return render(args[0],args[1],args[2],args[3],rgb);
}
