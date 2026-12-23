(function(){var s=document.querySelector('.sheet'),p=document.querySelectorAll('.page'),b=document.querySelectorAll('.nav button'),n=document.getElementById('num'),x=null;
function show(i){s.classList.toggle('turned',i===1);p[0].inert=i===1;p[1].inert=i===0;b[0].disabled=i===0;b[1].disabled=i===1;n.textContent='Seite '+(i+1)+' von 2'}
b[0].onclick=function(){show(0);b[1].focus()};b[1].onclick=function(){show(1);b[0].focus()};
document.addEventListener('keydown',function(e){if(e.key==='ArrowRight')show(1);if(e.key==='ArrowLeft')show(0)});
s.addEventListener('touchstart',function(e){x=e.touches[0].clientX},{passive:true});
s.addEventListener('touchend',function(e){var d=e.changedTouches[0].clientX-x;if(Math.abs(d)>70)show(d<0?1:0)},{passive:true});
document.addEventListener('click',function(e){if(e.target.closest('a.ref'))document.querySelector('details').open=true});
show(0)})();
