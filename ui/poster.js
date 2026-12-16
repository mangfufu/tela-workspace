// Original landscape covers for the library. No footage or model output is used.
const covers=new Map();
function poster(id=0){
 if(covers.has(id))return covers.get(id);
 const [night,sky,haze,sun,rock,x,y,r]=[
 ['#102e38','#538b88','#efc789','#fff3cc','#05191f',696,189,95],
 ['#401f36','#c45444','#ffbf65','#ffdaa4','#211120',390,174,117],
 ['#172143','#595696','#f39c98','#feeddc','#101127',765,200,67],
 ['#112431','#176794','#a6d6e7','#efffff','#0b1623',691,139,57],
 ['#432a22','#c08231','#ffe79d','#fff4c6','#291919',520,175,89],
 ['#1a2c25','#577863','#e1e9be','#f8ffef','#11241e',270,156,58],
 ['#331d31','#9e5063','#ffb397','#ffeed4','#231625',780,154,92]][id%7];
 const c=document.createElement('canvas'),w=c.width=1100,h=c.height=480,g=c.getContext('2d');
 let seed=991+id*521;const rnd=()=>((seed=seed*16807%2147483647)/2147483647);
 function fill(color,s=0,t=0,width=w,height=h){g.fillStyle=color;g.fillRect(s,t,width,height)}
 function circle(x,y,r,color){g.fillStyle=color;g.beginPath();g.arc(x,y,r,0,Math.PI*2);g.fill()}
 function grad(a,b,...colors){const l=g.createLinearGradient(0,a,0,b);colors.forEach((v,i)=>l.addColorStop(i/(colors.length-1),v));return l}
 const water=365;
 fill(grad(0,water,night,sky,haze));
 for(let i=0;i<185;i++)circle(rnd()*w,rnd()*175,rnd()*1.15,'#fff6dc88');
 const glow=g.createRadialGradient(x,y,0,x,y,r*3.6);glow.addColorStop(0,sun+'a0');glow.addColorStop(1,sun+'00');fill(glow);
 circle(x,y,r,sun);
 for(let i=0;i<100;i++){
   let u=rnd()*w,v=rnd()*230+55;
   g.beginPath();g.ellipse(u,v,10+rnd()*255,.3+rnd()*2,-.036,0,7);g.fillStyle=haze+'15';g.fill()
 }
 function tree(a,b,d){
   g.beginPath();g.moveTo(a,b-d);
   for(let j=1;j<=9;j++){g.lineTo(a-j*d*.018,b-d+j*d/10);g.lineTo(a-j*d*.009,b-d+(j-.5)*d/10)}
   g.lineTo(a,b+4);for(let j=9;j>=1;j--){g.lineTo(a+j*d*.02,b-d+j*d/10);g.lineTo(a+j*d*.008,b-d+(j-.35)*d/10)}g.closePath();g.fill()
 }
 const ridge=(k,front)=>{
    const phase=rnd()*8;
    const shape=u=>{let a=0;for(let j=1;j<=128;j*=2)a+=Math.sin(phase*j+u*j/105)*37/j**.89;
      return front?435+k*39+a*.48-Math.pow(Math.abs(u-(k?x*.68:x+70))/710,2)*197:
       224+k*31+a*(1-k*.09)-Math.min(130,Math.abs(u-x)*.18)*(k%2?.92:.64)+k*6};
    g.fillStyle=front?rock:grad(100,water,night,k<4?sky:haze);
    g.globalAlpha=front?.86:.33+k*.072;
    g.beginPath();g.moveTo(0,h);
    for(let u=0;u<w+2;u++)g.lineTo(u,shape(u)+rnd()*2);
    g.lineTo(w,h);g.fill();
    if(front||k>=3)for(let u=0;u<w;u+=1+rnd()*3)tree(u,shape(u)+3,front?rnd()**3*61+10:rnd()**2*14+2);
    g.globalAlpha=1;
    if(!front){const mist=grad(230+k*20,water+15,haze+'00',haze+'71');fill(mist)}
 };
 for(let k=0;k<5;k++)ridge(k,false);
 fill(grad(water,h,haze,sky,night),0,water,w,h-water);
 for(let u=water;u<h;u++){
    g.globalAlpha=.45;g.drawImage(c,0,water-1-(u-water)*2+rnd()*4-5,w,1,(rnd()-.5)*7,u,w,1);
    g.globalAlpha=1;
    for(let j=0;j<7;j++){let len=rnd()*(u-water)*.45;fill(sun+'66',x+rnd()*r*2-r,u,len,1);fill(night+'36',rnd()*w,u,rnd()*100,1)}
 }
 ridge(0,true);ridge(1,true);
 for(let i=0;i<7;i++){
   const a=(x>w*.5?x-280:x+220)+rnd()*145,b=120+rnd()*60,d=3+rnd()*6;
   g.lineWidth=1.6;g.strokeStyle=rock;g.beginPath();g.moveTo(a-d,b-2);g.quadraticCurveTo(a-d*.3,b-3,a,b+2);g.quadraticCurveTo(a+d*.2,b-2,a+d,b-4);g.stroke()
 }
 const data=g.getImageData(0,0,w,h);for(let i=0;i<data.data.length;i+=4){const v=(rnd()-.5)*18;for(let j=0;j<3;j++)data.data[i+j]+=v}
 g.putImageData(data,0,0);
 const result=c.toDataURL('image/jpeg',.9);covers.set(id,result);return result
}
