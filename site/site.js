const one=s=>document.querySelector(s),menu=one('.menu'),nav=one('nav'),details=one('details'),dialog=one('dialog')
function toggle(open){
 nav.classList.toggle('open',open)
 menu.setAttribute('aria-expanded',open)
 if(!open)details.open=false
}
menu.onclick=()=>toggle(!nav.classList.contains('open'))
document.addEventListener('keydown',e=>{
 if(e.key==='Escape'){
 if(details.open){details.open=false;one('summary').focus()}
 else if(nav.classList.contains('open')){toggle(false);menu.focus()}
 }
})
document.addEventListener('click',e=>{
 if(!details.contains(e.target))details.open=false
 if(!e.target.closest('header')||e.target.closest('a'))toggle(false)
 const tab=e.target.closest('[data-img]')
 if(tab){
 const section=tab.closest('section'),link=section.querySelector('.zoom')
 section.querySelectorAll('button').forEach(el=>el.setAttribute('aria-pressed',el===tab))
 link.href='/assets/screenshots/'+tab.dataset.img+'.webp'
 link.firstElementChild.src=link.href
 link.firstElementChild.alt=tab.innerText+' screenshot'
 link.setAttribute('aria-label','Enlarge '+tab.innerText)
 }
 const link=e.target.closest('.zoom')
 if(link){
 e.preventDefault()
 one('dialog img').src=link.href
 one('dialog img').alt=link.firstElementChild.alt
 dialog.showModal();dialog.scrollTo(0,0)
 }
})
dialog.onclick=()=>dialog.close()

const experience=one('#experience')
experience.onchange=()=>location.assign('/'+experience.value+'/')
try{localStorage.setItem('gcp.experience',experience.value)}catch{}
const form=one('#inquiry'),submit=form.querySelector('button'),statusBox=form.querySelector('[role=status]')
form.onsubmit=async e=>{
 e.preventDefault()
 if(submit.disabled)return
 submit.disabled=true
 submit.textContent='Sending…'
 statusBox.textContent=''
 const data=new FormData(form)
 const payload={...Object.fromEntries(data),modules:data.getAll('modules'),page:location.pathname}
 try{
  const response=await fetch('/api/contact',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)})
  if(!response.ok || (await response.json()).accepted!==true)throw Error()
  form.reset()
  statusBox.textContent='Thank you for contacting GCP.\nYour inquiry has been submitted successfully. Our team will get back to you shortly.'
 }catch{
  statusBox.textContent='We were unable to submit your inquiry. Please try again or contact us directly at soporte@pmsconsulting.cl.'
 }finally{
  submit.disabled=false
  submit.textContent='Send Inquiry'
 }
}
