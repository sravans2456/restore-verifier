const $=id=>document.getElementById(id)
const hex=b=>Array.from(new Uint8Array(b),x=>x.toString(16).padStart(2,'0')).join('')
const hash=async b=>hex(await crypto.subtle.digest('SHA-256',b))
function download(data,name){
 const a=$('save')
 URL.revokeObjectURL(a.href)
 a.href=URL.createObjectURL(new Blob([data]))
 a.download=name
 a.textContent='Download '+name
 a.hidden=false
}
$('go').onclick=async()=>{
 $('save').hidden=true
 $('go').disabled=true
 $('result').textContent='Working…'
 try{
 const r=await run()
 $('result').textContent=typeof r==='string'?r:JSON.stringify(r,null,2)
 }catch(e){$('result').textContent=e.message}
 finally{$('go').disabled=false}
}

async function run(){
 const files=$('folder').files,b=$('base').files[0],m=Object.create(null)
 if(!files.length)throw Error('Choose a folder with files.')
 for(const f of files)m[f.webkitRelativePath.split('/').slice(1).join('/')]=await hash(await f.arrayBuffer())
 if(!b){download(JSON.stringify(m,null,2),'manifest.json');return files.length+' files indexed. Save the manifest outside this folder.'}
 const a=JSON.parse(await b.text())
 if(!a||typeof a!=='object'||Array.isArray(a)||!Object.values(a).every(x=>/^[a-f0-9]{64}$/.test(x)))throw Error('Invalid manifest.')
 const keys=Object.keys(a)
 return {matched:keys.filter(k=>m[k]===a[k]).length,missing:keys.filter(k=>!(k in m)),changed:keys.filter(k=>k in m&&a[k]!==m[k]),unexpected:Object.keys(m).filter(k=>!Object.hasOwn(a,k))}
}
