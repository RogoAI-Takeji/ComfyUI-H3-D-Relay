"""H3 D Relay 1.0 | P-Image edit to MiniMax H3 FL2VA, 24 fps."""
import time
import uuid
from pathlib import Path
import torch
import nodes
import folder_paths
from comfy.nested_tensor import NestedTensor

CAT = "H3 D Relay"
PIPE = "H3_D_RELAY_V1"
SEED = ("INT", {"default":4201,"min":0,"max":2**53-1})

def native(key, **kwargs):
    implementation = nodes.NODE_CLASS_MAPPINGS.get(key)
    if implementation is None:
        raise RuntimeError("Update ComfyUI. Missing native node: " + key)
    return implementation.execute(**kwargs).result

class Edit:
    CATEGORY=CAT
    FUNCTION="encode"
    RETURN_TYPES=("CONDITIONING","LATENT")
    @classmethod
    def INPUT_TYPES(cls):
        return {"required":{"image":("IMAGE",),"clip":("CLIP",),"vae":("VAE",),
            "instruction":("STRING",{"multiline":True,"default":"Edit <Picture 1>. Change the sweater to a red crew neck knit. Preserve the face."})}}
    def encode(self,image,clip,vae,instruction):
        return native("PH3ImageConditioning",clip=clip,vae=vae,prompt=instruction,
            width=1536,height=864,images={"image_1":image})

def condition(state, initial=None):
    return native("MiniMaxH3ImageToVideo",clip=state["clip"],vae=state["vae"],
        prompt=state["text"],width=1024,height=576,length=124,first_frame=initial)

def extend(blank,positive,anchor,history):
    if "noise_mask" in blank:
        raise ValueError("Start with an empty unmasked H3 latent")
    video,audio=blank["samples"].tensors
    first=history[:,:,-1:]
    if first.shape!=video[:,:,:1].shape or first.shape!=anchor.shape:
        raise ValueError("Mismatched H3 video latents")
    ref={"kind":"image","latent_h":anchor.size(-2),"latent_w":anchor.size(-1),"latent":anchor}
    guides=[{"resolved_frame_index":t,"latent":history[:,:,i:i+1]} for i,t in enumerate((-8,-4,0))]
    pos=[[embedding,{**meta,"minimax_keyframes":guides,"minimax_refs":[ref]}] for embedding,meta in positive]
    v=video.clone()
    v[:,:,:1].copy_(first)
    masks=[torch.ones_like(z[:,:1],dtype=torch.float32) for z in (v,audio)]
    masks[0][:,:,:1].zero_()
    target=dict(blank,samples=NestedTensor((v,audio)),noise_mask=NestedTensor(tuple(masks)))
    return pos,target

def render(state,seed,image=None):
    start=time.monotonic()
    idx=len(state["parts"])+1
    print("H3 D Relay | start",idx,"seed",seed,flush=True)
    if idx==1:
        # Match the 8-bit PNG hand-off used in the comparison.
        pixels=image[:1,:,:,:3].clamp(0,1).mul(255).byte().float()/255
        positive,latent=condition(state,pixels)
        state["ref"]=positive[0][1]["minimax_keyframes"][0]["latent"].detach().float().cpu().clone()
    else:
        if "empty" not in state:
            state["empty"]=condition(state)
        cond,blank=state["empty"]
        positive,latent=extend(blank,cond,state["ref"],state["tail"])
    negative=nodes.ConditioningZeroOut().zero_out(positive)[0]
    sampled=nodes.common_ksampler(state["model"],seed,state["steps"],1.0,"euler","simple",positive,negative,latent,denoise=1.0)[0]
    z=sampled["samples"].tensors[0]
    if z.shape[:2]!=(1,24) or z.shape[2]<36 or tuple(z.shape[-2:])!=(36,64):
        raise ValueError("Expected FL2VA at 1024 x 576")
    if idx>1:
        error=(z[:,:,:1].cpu()-state["tail"][:,:,-1:]).abs().max().item()
        print("H3 D Relay | lock error",idx,error,flush=True)
        if not error<0.001:
            raise RuntimeError("Opening lock failed. Check ComfyUI / FL2VA model.")
    frames=nodes.VAEDecode().decode(state["vae"],{"samples":z})[0][:120].cpu()
    if tuple(frames.shape)!=(120,576,1024,3) or not torch.isfinite(frames).all() or not torch.isfinite(z).all():
        raise ValueError("Unexpected H3 output")
    # Frame index 119 is the 7th group boundary (7 * 17). Keep tokens 33,34,35.
    state["tail"]=z[:,:,33:36].detach().float().cpu().clone()
    block=frames.clamp(0,1).mul(255).byte().contiguous().numpy()
    state["parts"]=state["parts"]+(block,)
    print("H3 D Relay | complete",idx,round(time.monotonic()-start,2),"seconds",flush=True)
    return (state,)

class Start:
    CATEGORY=CAT
    FUNCTION="start"
    RETURN_TYPES=(PIPE,)
    RETURN_NAMES=("relay",)
    @classmethod
    def INPUT_TYPES(cls):
        return {"required":{"first_frame":("IMAGE",),"model":("MODEL",),"clip":("CLIP",),"vae":("VAE",),
          "motion":("STRING",{"multiline":True,"default":"A steady camera, slight movement, natural blinking."}),
          "seed":SEED,"steps":("INT",{"default":12,"min":1,"max":60}),
          "segments":("INT",{"default":6,"min":1,"max":6,"tooltip":"1 for a five second test, 6 for thirty seconds."})}}
    def start(self,first_frame,model,clip,vae,motion,seed,steps,segments):
        return render(dict(model=model,clip=clip,vae=vae,text=motion,steps=steps,limit=segments,parts=()),seed,first_frame)

class Next:
    CATEGORY=CAT
    FUNCTION="run"
    RETURN_TYPES=(PIPE,)
    RETURN_NAMES=("relay",)
    @classmethod
    def INPUT_TYPES(cls):
        return {"required":{"previous":(PIPE,),"segment":("INT",{"default":2,"min":2,"max":6}),"seed":SEED}}
    def run(self,previous,segment,seed):
        if segment>previous["limit"]:
            return (previous,)
        if segment!=len(previous["parts"])+1:
            raise ValueError("Check segment order 1 -> 2 -> 3 -> 4 -> 5 -> 6")
        return render(dict(previous),seed)

class Save:
    CATEGORY=CAT
    FUNCTION="save"
    RETURN_TYPES=()
    OUTPUT_NODE=True
    @classmethod
    def INPUT_TYPES(cls):
        return {"required":{"relay":(PIPE,)}}
    def save(self,relay):
        import av
        blocks=relay["parts"]
        if len(blocks)!=relay["limit"]:
            raise ValueError("Connect Save to the final relay output")
        directory=Path(folder_paths.get_output_directory())/"H3_D"
        directory.mkdir(exist_ok=True,parents=True)
        file=directory/("H3_D_%02ds_%s.mp4"%(5*len(blocks),uuid.uuid4().hex[:10]))
        tmp=file.with_suffix(".partial")
        with av.open(str(tmp),"w",format="mp4",options={"movflags":"+faststart"}) as mux:
            stream=mux.add_stream("libx264",rate=24)
            stream.width,stream.height=1024,576
            stream.pix_fmt="yuv420p"
            stream.options={"crf":"13","preset":"fast"}
            for block in blocks:
                for a in block:
                    for packet in stream.encode(av.VideoFrame.from_ndarray(a,format="rgb24")):
                        mux.mux(packet)
            for packet in stream.encode():
                mux.mux(packet)
        tmp.rename(file)
        print("H3 D Relay | saved",file.name,flush=True)
        return {"ui":{"text":["H3_D/"+file.name]}}

NODE_CLASS_MAPPINGS={"RogoPH3Edit":Edit,"RogoH3DStart":Start,"RogoH3DNext":Next,"RogoH3DSave":Save}
NODE_DISPLAY_NAME_MAPPINGS={"RogoPH3Edit":"P-Image Edit | 1536 x 864","RogoH3DStart":"H3 D Start | 1024 x 576","RogoH3DNext":"H3 D Next | +5s","RogoH3DSave":"H3 D Save | MP4 24fps"}

