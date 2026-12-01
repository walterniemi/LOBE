// A foreground timing pilot must not silently resume after visibility changes.
export function bindVisibility(documentLike,session,controller,emit,now=()=>performance.now()){
  const changed=()=>{
    emit({type:"visibility",hidden:documentLike.hidden,host_ms:now()});
    session.invalidate();
    controller.abort();
  };
  documentLike.addEventListener("visibilitychange",changed);
  if(documentLike.hidden)changed();
  return ()=>documentLike.removeEventListener("visibilitychange",changed);
}
