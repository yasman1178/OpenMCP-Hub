import time
from pathlib import Path
from app.config import settings
from app.database import prune_old_jobs

def cleanup_once():
    root=Path(settings.upload_dir); root.mkdir(parents=True,exist_ok=True)
    cutoff=time.time()-86400; removed=0
    for path in root.iterdir():
        try:
            if path.is_file() and path.stat().st_mtime<cutoff:
                path.unlink(missing_ok=True); removed+=1
        except OSError: pass
    return {"removed_files":removed,"removed_jobs":prune_old_jobs(30)}

if __name__=="__main__":
    while True:
        try: cleanup_once()
        except Exception: pass
        time.sleep(3600)
