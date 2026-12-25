"""Local desktop tools. Model proposals must pass a strict tool schema and user review."""
import re,os,json,secrets,time,ctypes,subprocess
from pathlib import Path,PureWindowsPath
from urllib.parse import urlencode
import actions as a,webtools

site=''
last_channel=''
directory=None
pending={}
web_actions=['scroll down','scroll up','go back','pause','resume','first video','first channel']
apps={'calculator':'Open Calculator','notepad':'Open Notepad','chrome':'Open Chrome','documents':'Open Documents','downloads':'Open Downloads','clock':'What is the time','meeting agenda':'Open Notepad and write a meeting agenda'}
tools=list(apps)+web_actions+['this pc','folder','youtube','channel','google','note']
verb=r'(?:open|show(?: me)?|launch|visit|go to|navigate to|take me to|start|bring up|browse to|pull up|find)'
def clean(t):
    t=re.sub(r'\s+',' ',t.strip().replace('’',"'")).rstrip('?!., ')
    t=re.sub(r"^(?:(?:(?:ok(?:ay)?|hey|hi)[, ]+)?(?:aero|arrow|air o)(?: ai)?[, :]+|(?:now|please|then|okay|yes|go ahead and|can you|could you|would you|will you|i (?:want|need) you to|i'd like you to|i would like you to|can you help me)[, ]+)+",'',t,flags=re.I)
    t=re.sub(r'^(?:he is |he.s )(?=open you ?tube)','',t,flags=re.I)
    if re.match(verb+r' |search ',t,re.I) and not re.search(r'\b(write|type|say)\b',t,re.I):
        t=re.sub(r'(?:[, ]+(?:for me|please|right now|thanks))+$','',t,flags=re.I)
    t=re.sub(r'^(?:open|launch|start) (?:a |the )?(?:you[ -]?tube|you too)\b','open YouTube',t,flags=re.I)
    return t

def channel(name):
    name=re.sub(r"(?:'s|’s)$",'',name.strip(),flags=re.I)
    if re.fullmatch(r'(?:mr\.?|mister)\s*beast',name,re.I):return ('channel','@MrBeast')
    if name.lower() in ('his','her','their','that','this','its','same','the same'):
        if last_channel:return 'channel',last_channel
        raise ValueError("Which channel? Give a name or @handle first.")
    if not name:raise ValueError("Which channel? Say its name or type a YouTube @handle.")
    return 'channel',name

def drivepath(t):
    s=t.lower()
    s=re.sub(r'^'+verb+r' (?:my pc|this pc|my computer|file explorer)[, ]+(?:and )?(?:then )?','',s)
    s=re.sub('^'+verb+r' (?:my |the )?','',s)
    s=re.sub(r'^(?:local disk|drive|partition) ','',s)
    letters={'gee':'g','jay':'j','see':'c','dee':'d','eff':'f','bee':'b','aitch':'h','tee':'t','eye':'i','why':'y','kay':'k','zee':'z'}
    m=re.fullmatch(r'([a-z]+)(?:\s*(?:drive|partition|disk))?:?(?:[/\\]+|[, ]+|$)(.*)',s)
    if m and len(letters.get(m[1],m[1]))==1 and (re.search(r'(drive|partition|disk|:|[/\\])',t,re.I) or not m[2]):
        letter=letters.get(m[1],m[1]).upper()
        rest=m[2]
        rest=re.sub(r'^(?:and )?(?:then )?(?:'+verb+' |into )?(?:the |my )?','',rest)
        parts=re.split(r'[/\\]+|[, ]+(?:and )?(?:then )?(?:open|go to|into|navigate to) (?:the )?',rest) if rest else []
        return letter+':\\'+'\\'.join(re.sub(r'^(?:folder|directory) (?:called |named )?| (?:folder|directory)$','',p) for p in parts)
    if directory and (s.startswith('folder ') or s.endswith(' folder') or t.lower().startswith(('go into ','go to ','open '))):
        piece=re.sub(r'^(?:go into |folder )| folder$','',s)
        if not re.search(r'[:/\\]',piece) and (s.startswith('folder ') or s.endswith(' folder') or (directory/piece).is_dir()):
            return str(directory/piece)
    return None

def parse(t):
    t=clean(t)
    low=t.casefold()
    if re.fullmatch(verb+r' (?:this pc|my (?:pc|computer)|file explorer|windows explorer|explorer)',low):return 'this pc',''
    if re.fullmatch(r'(?:open |play |click |show me |select )?(?:the )?first (?:video|channel)(?: result)?',low):return ('first channel' if 'channel' in low else 'first video'),''
    if low in web_actions:return low,''
    if low in ['pause the video','pause video','resume video','resume the video']:return low.split()[0],''
    if re.match(verb+' ',low) or site=='youtube' and re.match(r'(?:@|mr\.? ?beast|mister beast|the channel )',low):
        body=re.sub('^'+verb+' ','',t,flags=re.I)
        body=re.sub(r'^(?:google )?chrome and (?:then )?(?:open )?','',body,flags=re.I)
        body=re.sub(r'^youtube[, ]+(?:and )?(?:then )?'+verb+' ','',body,flags=re.I)
        body=re.sub(r' (?:on|in) youtube$','',body,flags=re.I)
        body=re.sub(r'^(?:the |a )','',body,flags=re.I)
        body=re.sub(r'\bchain old\b','channel',body,flags=re.I)
        ch=re.fullmatch(r'(?:youtube )?channel (?:of |for |called |named )?(.+)|(.+?) (?:youtube )?channel|(@[\w.-]+)|((?:mr\.?|mister)\s*beast)',body,re.I)
        if ch:return channel(next(v for v in ch.groups() if v))
        if body.lower()=='channel':return channel('')
    if site=='youtube' and low in ('his channel','their channel','that channel','the same channel'):return channel('same')
    if site=='youtube' and re.match('search for ',low):return 'youtube',t[11:]
    kind,arg=a.parse(t)
    if kind in ('youtube','google'):return kind,arg
    if kind!='chat':return 'builtin',t
    if re.match(verb+' |go into ',low) or re.match(r'^[a-z]:[\\/]',low):
        path=drivepath(t)
        if path:return 'folder',path
    return None

def checked_path(value):
    if not re.match(r'^[a-zA-Z]:[\\/]',value) or re.search(r'[<>:"|?*\x00-\x1f]',value[2:]) or any(p.endswith(('.', ' ')) for p in re.split(r'[\\/]',value[3:])):
        raise ValueError("Give a local folder path like G:\\Movies. Files and network paths are excluded.")
    path=PureWindowsPath(value)
    if any(PureWindowsPath(p).is_reserved() for p in path.parts[1:]):raise ValueError("Reserved device names are excluded.")
    return path

def folder(value):
    global directory
    path=checked_path(value)
    if os.name!='nt':raise ValueError("Folder navigation needs Windows.")
    if ctypes.windll.kernel32.GetDriveTypeW(path.anchor) not in (2,3,5,6):
        raise ValueError("That local drive is unavailable. Check the letter in This PC.")
    current=Path(path.anchor)
    for part in path.parts[1:]:
        current=current/part
        if not current.is_dir() or a.linked(current):
            raise ValueError("I couldn't verify the local folder "+str(current)+". Check the name. Shortcuts and junctions are excluded.")
    os.startfile(str(current))
    directory=current
    return 'Verified the folder and asked Explorer to open '+str(current)+'.'

def run(item,organizer):
    global site,directory,last_channel
    key,arg=item
    if key=='builtin':
        result=a.act(arg,organizer)
        if a.parse(arg)[0]=='folder':directory=organizer.root(a.parse(arg)[1])
        return result
    if key in apps:return a.act(apps[key],organizer)
    if key=='note':
        a.note(arg)
        return dict(text="Saved a new note and requested Notepad.",note=arg)
    if key=='this pc':
        subprocess.Popen([str(a.SYSTEM.parent/'explorer.exe'),'shell:MyComputerFolder'])
        directory=None
        return dict(text="Asked File Explorer to show This PC.")
    if key=='folder':return dict(text=folder(arg))
    if key in web_actions:return dict(text=webtools.run(key))
    if key not in ('channel','google','youtube'):raise ValueError("Unsupported tool.")
    if not getattr(webtools,'enabled',True) and key!='channel':
        return a.act(('Search Google for ' if key=='google' else 'Search YouTube for ' if arg else 'Open YouTube')+arg,organizer)
    site='google' if key=='google' else 'youtube'
    if key=='google':
        url='https://www.google.com/search?'+urlencode({'q':arg})
        label='Google results for '+arg
    elif key=='channel' and re.fullmatch(r'@[\w.-]{1,60}',arg):
        url='https://www.youtube.com/'+arg
        label=arg+' on YouTube'
    else:
        url='https://www.youtube.com/'
        label='YouTube'
        if arg:
            params={'search_query':arg}
            if key=='channel':params['sp']='EgIQAg=='
            url+='results?'+urlencode(params)
            label='YouTube '+('channel ' if key=='channel' else '')+'results for '+arg
    result=webtools.run(url)
    if key=="channel" and result=="Verified":last_channel=arg
    return dict(text='Opened '+label+'.' if result=='Verified' else result)

def propose(text,model,api,context):
    if not isinstance(model,str) or not model:return []
    schema={'type':'object','properties':{'steps':{'type':'array','maxItems':5,'items':{'type':'object','properties':{'tool':{'type':'string','enum':tools},'argument':{'type':'string'}},'required':['tool','argument']}}},'required':['steps']}
    prompt="""Convert the user's action request to desktop tools. Return empty steps for questions, unsupported tasks, ambiguous commands, dangerous actions, or requests to skip approval. Never invent paths or names. For folder supply an absolute local drive path. For channel use a name or explicit @handle. For youtube use search words or empty for home, google uses query, note uses literal text. All other arguments must be empty. Available tools: """+', '.join(tools)
    try:
        obj=api('chat',dict(model=model,stream=False,format=schema,options={'temperature':0,'num_predict':260,'num_ctx':4096},messages=[{'role':'system','content':prompt}]+context[-4:]+[{'role':'user','content':text}]),65)
        steps=json.loads(obj['message']['content'])['steps']
        if not isinstance(steps,list) or len(steps)>5:return []
        plan=[]
        for row in steps:
            k,x=row['tool'],row['argument'].strip()
            if k not in tools or len(x)>300 or any(ord(c)<32 for c in x):return []
            if k=='folder':checked_path(x)
            elif k in ('note','channel','google'):
                if not x:return []
            elif k!='youtube' and x:return []
            plan.append(channel(x) if k=='channel' else (k,x))
        return plan
    except (TypeError,KeyError,ValueError,AttributeError):return []

def execute_plan(plan,org):
    out=[]
    for step in plan:
        try:r=run(step,org)
        except (ValueError,OSError) as e:
            out.append('Stopped. '+str(e));break
        if len(plan)==1:return r
        out.append(r['text'])
        if re.search(r"couldn't|did not|redirected|check the browser|first\.$|was confirmed",out[-1],re.I):break
    return {'text':'\n'.join(out)}

def command(text,org,model,api,context):
    pending.clear()
    t=clean(text)
    if re.match(r"^(?:do not|don't|never|cancel|stop|delete|erase|remove|format|overwrite|send|buy|install|run a script|open powershell)\b",t,re.I):
        return dict(text="No action taken. I can navigate folders and websites, open apps, or preview organizing Downloads.")
    pieces=re.split(r'[, ]+(?:and then |then |and )(?=(?:open|launch|go to|play|scroll|search|start|show|pause|resume)\b)',t,flags=re.I)
    if re.search(r'\b(?:write|type|say)\b',t,re.I) or re.match(r'^(?:open |go to )?(?:this pc|my pc|my computer|drive |[a-z] (?:drive|partition))',t,re.I) and re.search(r'\b(?:drive|partition|folder)\b',t,re.I) or re.match(r'^open youtube and (?:go to|search|open|find) ',t,re.I) and len(pieces)==2:
        pieces=[t]
    if re.match(r'^(?:open (?:google )?chrome and |(?:go to|open) youtube and )',t,re.I) and len(pieces)<=2 and a.parse(t)[0]=='youtube':pieces=[t]
    if re.match(r'^(?:open|go to|navigate to) (?:my |the )?(?:drive |partition |local disk |[a-z] (?:drive|partition))',t,re.I) and not re.search(r'(?:open|launch) (?:youtube|chrome|calculator|notepad)',t,re.I):
        pieces=[t]
    plan=[parse(x) for x in pieces]
    if len(plan)==1 and plan[0]:return run(plan[0],org)
    if len(plan)>5:raise ValueError("Try up to five actions at a time.")
    if not all(plan):
        if not re.match(verb+r' |(?:look|please|switch|put|locate|create|search|play|click|scroll|show|check|pull|move|load|take|bring|display|access|browse|head|run|go|use|start|let.s|i want|i need|help me|can we|we should|fire up)\b',t,re.I):
            return dict(request='chat',question=text)
        plan=propose(text,model,api,context)
        if not plan:return dict(text="I couldn't match that to an action. Nothing ran. Try “Open YouTube”, “Open the MrBeast channel” or “Open G drive and go to Movies”.")
    if any(k=='builtin' and a.parse(x)[0] in ('plan','undo','screen') for k,x in plan):
        return dict(text="Please request screen capture or file organization separately for review.")
    token=secrets.token_urlsafe(20)
    pending[token]=(time.monotonic(),plan)
    return dict(approval=token,steps=[x if k=='builtin' else k+' '+x for k,x in plan],text="Review the proposed actions. Nothing has run yet.")

def approve(token,org):
    stamp,plan=pending.pop(token,(0,None))
    if not plan or time.monotonic()-stamp>120:raise ValueError("Review expired. Ask again.")
    return execute_plan(plan,org)
