/* Ortak kod: özellik katsayıları (%), CSV okuma, form çizimi. Katsayılar varsayımdır. */
const $=id=>document.getElementById(id);
const tl=n=>Math.round(n).toLocaleString("tr-TR")+" ₺";
const K={
konut:[
{id:"yas",t:"Bina yaşı",o:[["0–5 yıl",8],["6–15 yıl",0],["16–25 yıl",-7],["26+ yıl",-14]],d:1},
{id:"kat",t:"Kat",o:[["Zemin/bodrum",-6],["Ara kat",0],["En üst kat",-3]],d:1},
{id:"oda",t:"Oda sayısı",o:[["1+1",3],["2+1",1],["3+1",0],["4+1 ve üzeri",-2]],d:2,alan:[55,85,115,150]},
{id:"otopark",t:"Otopark",o:[["Yok",0],["Açık",1.5],["Kapalı",3.5]],d:0},
{id:"asansor",t:"Asansör",v:3},{id:"havuz",t:"Havuz",v:4},{id:"guvenlik",t:"Güvenlik",v:3},
{id:"hastane",t:"Hastane yakın",v:2},{id:"okul",t:"Okul yakın",v:2},{id:"kamu",t:"Kamu kurumu yakın",v:1}],
arsa:[
{id:"imar",t:"İmar durumu",o:[["Konut imarlı",0],["Ticari imarlı",15],["Tarla/imarsız",-35]],d:0},
{id:"egim",t:"Arazi eğimi",o:[["Düz",0],["Eğimli",-8]],d:0},
{id:"yol",t:"Yola cephe",v:8},{id:"altyapi",t:"Elektrik-su-yol var",v:10},
{id:"hastane",t:"Hastane yakın",v:2},{id:"okul",t:"Okul yakın",v:2}]};
function ozForm(box,tur){
  $(box).innerHTML=K[tur].map(k=>k.o
   ?`<label>${k.t}<select id="o_${k.id}">${k.o.map((x,i)=>`<option value="${i}"${i===k.d?" selected":""}>${x[0]}</option>`).join("")}</select></label>`
   :`<label class="cb"><input type="checkbox" id="o_${k.id}">${k.t}</label>`).join("");
  if(typeof OTOALAN!=="undefined")K[tur].forEach(k=>{if(!k.alan)return;const e=$("o_"+k.id);if(e)e.onchange=()=>{const m=$("m2");if(m&&(m.value===""||m.dataset.auto==="1")){m.value=k.alan[+e.value];m.dataset.auto="1"}}});
}
function readOz(tur){const o={};K[tur].forEach(k=>{const e=$("o_"+k.id);o[k.id]=k.o?+e.value:(e.checked?1:0)});return o}
function ayarlar(tur,oz){
  const r=[];(K[tur]||[]).forEach(k=>{
    if(k.o){const s=k.o[k.id in oz?oz[k.id]:k.d];if(s&&s[1])r.push([k.t+": "+s[0],s[1]])}
    else if(oz[k.id])r.push([k.t,k.v]);
  });return r}
const topAy=a=>Math.max(-40,Math.min(40,a.reduce((s,x)=>s+x[1],0)));
function ozStr(tur,oz){return K[tur].filter(k=>k.o?oz[k.id]!==k.d:oz[k.id]).map(k=>k.id+"="+oz[k.id]).join(";")}
function parseOz(s){const o={};(s||"").split(";").forEach(p=>{const [a,b]=p.split("=");if(a&&b!==undefined)o[a.trim()]=+b});return o}
function parseCsv(t){
  return t.split(/\r?\n/).map(l=>l.trim()).filter(l=>l&&!l.startsWith("il,")).map(l=>{
    const c=l.split(",").map(x=>x.trim());
    return {il:c[0],ilce:c[1],mahalle:c[2],tur:c[3],m2:+c[4],fiyat:+c[5],tarih:c[6]||"",oz:c[7]||""};
  }).filter(x=>x.il&&x.ilce&&x.mahalle&&K[x.tur]&&x.m2>0&&x.fiyat>0);
}
