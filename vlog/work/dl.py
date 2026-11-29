from huggingface_hub import snapshot_download
import sys
for r in ["ivrit-ai/whisper-large-v3-turbo-ct2","Systran/faster-whisper-large-v3"]:
    try:
        p=snapshot_download(r, local_dir="/workspace/prime/vlog/work/models/"+r.split('/')[1]); print("OK",r,p); break
    except Exception as e: print("FAIL",r,str(e)[:200])
