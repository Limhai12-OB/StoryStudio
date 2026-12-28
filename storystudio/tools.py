"""Local proof adapters. Only trusted Python callers select scripts and tool options."""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from .storage import ROOT, digest, path, require, space, write

FIXTURE = ROOT / "experiments/render-proof/scene.py"
TRUSTED = {FIXTURE:"390d54542130cc18d5b925e67709e291c70d3dcc8064600bb77edc6754cd01ac"}


def binary(tool):
    require(tool in ("blender","ffmpeg","ffprobe"), "unsupported binary")
    exe = shutil.which(tool)
    require(exe and Path(exe).is_absolute(), f"{tool} missing from trusted PATH")
    return exe


def version(tool):
    flag = "--version" if tool=="blender" else "-version"
    return subprocess.check_output([binary(tool),flag], timeout=15, text=True,
                                   env={"PATH":os.environ["PATH"]}).splitlines()[0]


def invoke(tool, args, work, timeout=45):
    env = {"PATH":os.environ["PATH"],"PWD":str(work),"HOME":str(work),
           "XDG_CONFIG_HOME":str(work/"config"),"XDG_CACHE_HOME":str(work/"cache")}
    log = work / (tool+".log")
    with log.open("ab") as stream:
        try:
            result = subprocess.run([binary(tool),*args], cwd=work, env=env,
                                    timeout=timeout, stdin=subprocess.DEVNULL,
                                    stdout=subprocess.PIPE,stderr=stream)
        except subprocess.TimeoutExpired:
            stream.write(b"timeout\n")
            raise
        stream.write(result.stdout + f"\nexit={result.returncode}\n".encode())
    require(result.returncode==0, f"{tool} exit {result.returncode}, see {log}")
    return result.stdout


def probe(work, media):
    data=invoke("ffprobe",["-v","error","-protocol_whitelist","file","-show_streams",
                          "-count_frames","-of","json",str(media)],work)
    return json.loads(data)["streams"]


def promote(source, dest):
    require(source.is_file() and source.stat().st_size>0, "empty media")
    sha=digest(source.read_bytes())
    target=path(dest,f"{sha}{source.suffix}")
    if target.exists():
        require(digest(target.read_bytes())==sha,"archived media changed")
    else:
        os.replace(source,target)
    require(digest(target.read_bytes())==sha,"promotion mismatch")
    return target


def blender(work, dest, script=FIXTURE):
    require(script in TRUSTED and digest(script.read_bytes())==TRUSTED[script],
            "unapproved Blender script")
    invoke("blender",["-b","--factory-startup","--disable-autoexec","-t","2",
                      "--python-exit-code","1","-P",str(script),
                      "--python-expr","import bpy; bpy.context.scene.render.resolution_percentage=25",
                      "-o",str(work/"####"),"-f","61"],work)
    frame = work/"0061.png"
    check_video(work,frame,"png",1)
    return promote(frame,dest)


def check_video(work,media,codec,count):
    stream=probe(work,media)[0]
    require((stream["codec_name"],stream["width"],stream["height"],int(stream["nb_read_frames"]))
            == (codec,270,480,count), "unexpected fixture stream")
    invoke("ffmpeg",["-v","error","-xerror","-protocol_whitelist","file","-i",str(media),
                     "-f","null","-"],work)


def ffmpeg(work,dest,frame):
    clip=work/"test.mp4"
    invoke("ffmpeg",["-nostdin","-v","error","-protocol_whitelist","file","-loop","1",
                     "-framerate","30","-i",str(frame),"-frames:v","3","-pix_fmt","yuv420p",
                     "-c:v","libx264",str(clip)],work)
    check_video(work,clip,"h264",3)
    return promote(clip,dest)


def smoke(root):
    space(root,128*1024**2)
    dest=path(root,"media")
    dest.mkdir(exist_ok=True)
    work=Path(tempfile.mkdtemp(dir=dest))
    image=blender(work,dest)
    video=ffmpeg(work,dest,image)
    report={"versions":versions(),"frame":image.name,"video":video.name}
    write(work/"result.json",report)
    return report


def versions():
    return {t:version(t) for t in ("blender","ffmpeg","ffprobe")}
