function appendMessage(text, cls, photos = null, files = null){
  const m = document.createElement('div');
  m.className = 'bubble ' + cls + ' fade-in';

  const content = document.createElement('div');
  content.className = 'bubble-content';
  content.innerText = text;

  m.appendChild(content);

  // Add files if provided
  if(files && files.length > 0){
    const fileContainer = document.createElement('div');
    fileContainer.className = 'file-container';
    fileContainer.style.cssText = 'display: grid; gap: 8px; margin-top: 12px;';
    
    files.forEach(file => {
      const fileDiv = document.createElement('div');
      fileDiv.style.cssText = 'background: #f0f0f0; padding: 12px; border-radius: 8px; display: flex; justify-content: space-between; align-items: center; border: 1px solid #ddd;';
      
      const fileInfo = document.createElement('div');
      fileInfo.style.cssText = 'flex: 1; display: flex; align-items: center; gap: 8px;';
      
      const fileIcon = document.createElement('span');
      fileIcon.innerText = '📄';
      fileIcon.style.cssText = 'font-size: 20px;';
      
      const nameDiv = document.createElement('div');
      nameDiv.style.cssText = 'flex: 1;';
      const nameSpan = document.createElement('div');
      nameSpan.style.cssText = 'font-weight: 600; word-break: break-word; color: #333;';
      nameSpan.innerText = file.name;
      nameDiv.appendChild(nameSpan);
      
      if(file.category){
        const catSpan = document.createElement('div');
        catSpan.style.cssText = 'font-size: 12px; color: #666; margin-top: 2px;';
        catSpan.innerText = file.category;
        nameDiv.appendChild(catSpan);
      }
      
      fileInfo.appendChild(fileIcon);
      fileInfo.appendChild(nameDiv);
      
      const downloadBtn = document.createElement('a');
      downloadBtn.href = file.download_url;
      downloadBtn.style.cssText = 'background: #5b46f6; color: white; padding: 8px 14px; border-radius: 6px; text-decoration: none; cursor: pointer; font-weight: 600; font-size: 13px; white-space: nowrap; margin-left: 8px;';
      downloadBtn.innerText = '⬇️ Download';
      downloadBtn.target = '_blank';
      
      fileDiv.appendChild(fileInfo);
      fileDiv.appendChild(downloadBtn);
      fileContainer.appendChild(fileDiv);
    });
    
    m.appendChild(fileContainer);
  }

  // Add photos if provided
  if(photos && photos.length > 0){
    const photoContainer = document.createElement('div');
    photoContainer.className = 'photo-container';
    photoContainer.style.cssText = 'display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 8px; margin-top: 8px;';
    
    photos.forEach(photo => {
      const photoDiv = document.createElement('div');
      photoDiv.style.cssText = 'border-radius: 8px; overflow: hidden; border: 1px solid #ddd; position: relative;';
      
      const img = document.createElement('img');
      img.src = photo.path;
      img.alt = photo.category;
      img.style.cssText = 'width: 100%; height: 150px; object-fit: cover; cursor: pointer;';
      img.onclick = () => {
        const modal = document.createElement('div');
        modal.style.cssText = 'position: fixed; top: 0; left: 0; right: 0; bottom: 0; background: rgba(0,0,0,0.8); display: flex; align-items: center; justify-content: center; z-index: 1000;';
        const modalImg = document.createElement('img');
        modalImg.src = photo.path;
        modalImg.style.cssText = 'max-width: 90%; max-height: 90%; border-radius: 8px;';
        modal.appendChild(modalImg);
        modal.onclick = () => modal.remove();
        document.body.appendChild(modal);
      };
      
      const label = document.createElement('div');
      label.className = 'photo-label';
      label.style.cssText = 'padding: 4px; background: rgba(0,0,0,0.5); color: white; font-size: 12px; text-align: center;';
      label.innerText = photo.category;
      
      const downloadBtn = document.createElement('button');
      downloadBtn.style.cssText = 'position: absolute; bottom: 4px; right: 4px; background: #4CAF50; color: white; border: none; padding: 6px 10px; border-radius: 4px; cursor: pointer; font-size: 12px; font-weight: 600; z-index: 10;';
      downloadBtn.innerText = '⬇️';
      downloadBtn.title = 'Download photo';
      downloadBtn.onclick = (e) => {
        e.stopPropagation();
        if (photo.id) {
          window.location.href = `/download-photo/${photo.id}`;
        }
      };
      
      photoDiv.appendChild(img);
      photoDiv.appendChild(label);
      photoDiv.appendChild(downloadBtn);
      photoContainer.appendChild(photoDiv);
    });
    
    m.appendChild(photoContainer);
  }

  const ts = document.createElement('div');
  ts.className = 'bubble-time';
  ts.innerText = new Date().toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'});

  m.appendChild(ts);
  document.getElementById('messages').appendChild(m);
  m.scrollIntoView({behavior:'smooth', block:'end'});
  // remove fade class after animation
  setTimeout(()=> m.classList.remove('fade-in'), 800);
}

function send(){
  let msg=document.getElementById("msg").value.trim();
  if(!msg) return;
  document.getElementById('msg').value='';
  appendMessage(msg, 'user');
    fetch("/ask",{method:"POST",credentials:'same-origin',headers:{'Content-Type':'application/json'},
  body:JSON.stringify({message:msg})})
  .then(r=>r.json()).then(j=>{
    appendMessage(j.reply, 'bot', j.photos || null, j.files || null);
    loadThreads();
    // trigger a lightweight autosave immediately after a reply so recent exchanges persist
    try{ autoSaveRequest(); }catch(e){ /* ignore */ }
  }).catch(()=>{
    appendMessage('Oops, something went wrong. Try again later.','bot');
  });
}

function loadThreads(){
  return fetch('/api/threads', {credentials:'same-origin'}).then(r=>r.json()).then(j=>{
     const el=document.getElementById('threads'); el.innerHTML='';
    j.threads.forEach(t=>{
      const row = document.createElement('div');
      row.dataset.threadId = t.id;
      const n = document.createElement('div'); n.className='thread-name'; n.innerText = t.name;
      const m = document.createElement('div'); m.className='thread-meta'; m.innerText = new Date(t.created_at).toLocaleString();
      const del = document.createElement('button'); del.className='thread-delete'; del.innerText='Delete';
      del.onclick = (ev)=>{
        ev.stopPropagation();
        if(!confirm('Delete this saved conversation?')) return;
        fetch('/delete_thread/'+t.id, {method:'POST', credentials:'same-origin'}).then(r=>r.json()).then(j=>{
          if(j.status==='ok'){
            row.remove();
          } else alert('Delete failed');
        }).catch(()=>alert('Delete failed'));
      };
      row.appendChild(n); row.appendChild(m); row.appendChild(del);
      row.onclick = ()=> loadThread(t.id);
      el.appendChild(row);
    });
    return j;
  }).catch(()=>{return {threads:[]};});
}

function saveThread(){
  const name = document.getElementById('threadName').value.trim() || 'Saved Chat';
    fetch('/save_thread',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({name})})
  .then(r=>r.json()).then(j=>{
    document.getElementById('threadName').value='';
    // reload threads and highlight the saved item
    loadThreads().then(()=>{
      if(j.thread_id){
        const item = document.querySelector('[data-thread-id="'+j.thread_id+'"]');
        if(item){
          item.scrollIntoView({behavior:'smooth', block:'center'});
          item.classList.add('highlight');
          setTimeout(()=> item.classList.remove('highlight'), 2200);
        }
      }
    });
  }).catch(()=>alert('Save failed'))
}

function newChat(){
  if(!confirm('Start a new chat? This will clear the current unsaved messages.')) return;
  // autosave before clearing
    fetch('/autosave_thread',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({})})
  .finally(()=>{
    fetch('/new_chat',{method:'POST', credentials:'same-origin'}).then(r=>r.json()).then(j=>{
      document.getElementById('messages').innerHTML='';
      loadThreads();
      document.getElementById('msg').focus();
    }).catch(()=>alert('Could not start a new chat'))
  })
}

function autoSaveRequest(){
  // lightweight autosave; server will ignore if no messages
    fetch('/autosave_thread',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({}), keepalive:true})
  .then(r=>r.json()).then(j=>{
    if(j.status==='ok'){
      loadThreads().then(()=>{
        if(j.thread_id){
          const item = document.querySelector('[data-thread-id="'+j.thread_id+'"]');
          if(item){
            item.scrollIntoView({behavior:'smooth', block:'center'});
            item.classList.add('highlight');
            setTimeout(()=> item.classList.remove('highlight'), 1800);
          }
        }
      });
    }
  }).catch(()=>{});
}

// autosave every 60 seconds
setInterval(autoSaveRequest, 60000);

// try to autosave before unload
window.addEventListener('beforeunload', ()=>{
  try{ navigator.sendBeacon('/autosave_thread', JSON.stringify({})); }catch(e){ /* ignore */ }
});

function loadThread(id){
  fetch('/load_thread/'+id, {credentials:'same-origin'}).then(r=>r.json()).then(j=>{
    const m = document.getElementById('messages'); m.innerHTML='';
    j.messages.forEach(msg=> appendMessage(msg.message, msg.sender, msg.photos || null, msg.files || null));
  });
}

window.addEventListener('load', ()=>{
  loadThreads();
  // add small fade to existing server-rendered bubbles
  document.querySelectorAll('#messages .bubble').forEach(b=> b.classList.add('fade-in'));
  setTimeout(()=> document.querySelectorAll('#messages .bubble.fade-in').forEach(b=> b.classList.remove('fade-in')), 900);
});
