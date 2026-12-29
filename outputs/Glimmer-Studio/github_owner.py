"""Interactive Git client for an owner-selected checkout. No remote write operations exposed as MCP tools."""
import ctypes
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

def require(condition, message):
    if not condition:
        raise ValueError(message)

def repository(value):
    require(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}',value)
            and '..' not in value and not value.endswith('/.'),'Use a GitHub owner/repository name.')
    return value

def branch_name(value):
    require(re.fullmatch(r'glimmer/[A-Za-z0-9][A-Za-z0-9._/-]{0,110}',value)
            and all(p and not p.startswith('.') and not p.endswith(('.','.lock')) for p in value.split('/'))
            and '..' not in value,'Choose glimmer/ followed by a descriptive branch name.')
    return value

def approval(action, description):
    # A project process cannot supply a reply through stdin. No consent flag or stored answer.
    require(sys.platform=='win32' and sys.stdin.isatty(),'Open GitHub.cmd at the desktop for this action.')
    return ctypes.windll.user32.MessageBoxW(None,description+'\n\nAllow this one action?',
                                             'Glimmer Workshop | '+action,0x124)==6

def execute(path, program, *args):
    binary=shutil.which(program)
    require(binary,program+' is required on PATH.')
    env={k:v for k,v in os.environ.items() if not k.upper().startswith(('GIT_','GH_','GITHUB_'))}
    env.update(GIT_TERMINAL_PROMPT='0',GH_PROMPT_DISABLED='1',GH_HOST='github.com',
               GH_NO_UPDATE_NOTIFIER='1',GIT_LITERAL_PATHSPECS='1')
    flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
    p=subprocess.run([binary,*args],cwd=path,env=env,stdin=subprocess.DEVNULL,capture_output=True,
                     encoding='utf8',errors='replace',timeout=180,creationflags=flags)
    if p.returncode:
        raise RuntimeError(f'{program} {args[0]} failed. Check your checkout, remote and GitHub sign-in. No retry was sent.')
    return p.stdout.strip()

def git(path,*args):
    return execute(path,'git',*args)

def remote(path):
    root=Path(git(path,'rev-parse','--show-toplevel')).resolve()
    require(root==path.resolve(),'Select the checkout root.')
    fetch=git(root,'remote','get-url','--all','origin')
    push=git(root,'remote','get-url','--push','--all','origin')
    match=re.fullmatch(r'(?:https://github\.com/|git@github\.com:)([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+?)(?:\.git)?',fetch)
    require(match and push==fetch,'Choose a checkout with a single matching GitHub origin for fetch and push.')
    return repository(match[1]),fetch

def head(path):
    return git(path,'symbolic-ref','--short','HEAD'),git(path,'rev-parse','--verify','HEAD^{commit}')

def clean(path):
    require(not git(path,'status','--porcelain'),'Save or commit local edits first.')

def create(path,name):
    clean(path)
    git(path,'switch','-c',branch_name(name))
    require(head(path)[0]==name,'Branch did not switch.')

def commit(path,message):
    branch,sha=head(path)
    branch_name(branch)
    require(message.strip() and len(message)<=200,'Enter a short commit message.')
    tree=git(path,'write-tree')
    report=git(path,'diff','--cached','--stat')
    require(report,'Review changes and stage the intended files in Git first.')
    print(report)
    if not approval('Commit staged changes',f'{path}\n{branch}\n{message}\n\n{report[:1500]}'):
        return 'Cancelled.'
    require(head(path)==(branch,sha) and git(path,'write-tree')==tree,'Staged work changed. Review again.')
    git(path,'commit','-m',message)
    return 'Committed '+head(path)[1]

def publish(path):
    repo,url=remote(path)
    branch,sha=head(path)
    branch_name(branch)
    clean(path)
    report=git(path,'log','-5','--oneline','--no-decorate')
    label=f'Push {sha}\nTo github.com/{repo}\nBranch {branch}\n\nRecent commits\n{report[:1000]}'
    if not approval('Push one branch',label):
        return 'Cancelled. No push.'
    require((repo,url)==remote(path) and (branch,sha)==head(path),'Destination or commit changed. Review again.')
    clean(path)
    # Pin a single ref and SHA, with no forced update, implicit tags, or submodule pushes.
    git(path,'-c','push.followTags=false','push','--porcelain',
        '--recurse-submodules=no',url,sha+':refs/heads/'+branch)
    return 'Pushed '+sha+' to '+repo+' '+branch

def pull_request(path,base,title,body):
    repo,url=remote(path)
    branch,sha=head(path)
    branch_name(branch)
    require(base!=branch and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_./-]{0,120}',base),'Choose a different existing base branch.')
    git(path,'check-ref-format','--branch',base)
    require(0<len(title.strip())<=180 and len(body)<=3000,'Supply a title and a short description.')
    def synced():
        return git(path,'ls-remote','--heads',url,'refs/heads/'+branch)==sha+'\trefs/heads/'+branch
    require(synced(),'The remote branch must already match this commit. Approve a push separately.')
    if not approval('Open a draft pull request',f'{repo}\n{branch} into {base}\n{sha}\n\n{title}\n{body}'):
        return 'Cancelled. No pull request.'
    require((repo,url)==remote(path) and (branch,sha)==head(path) and synced(),'Branch changed. Review again.')
    return execute(path,'gh','pr','create','--draft','--repo',repo,'--head',branch,'--base',base,'--title',title,'--body',body)

def main():
    require(sys.stdin.isatty(),'Open GitHub.cmd directly.')
    print('Use a trusted local checkout. Git and GitHub CLI handle sign-in. Never paste tokens here.')
    choice=input('Choose clone, update, branch, commit, push or pr > ').strip().lower()
    if choice=='clone':
        name=repository(input('GitHub owner/repository > ').strip())
        target=Path(input('New local folder > ').strip().strip('"')).resolve()
        require(target.parent.is_dir() and not target.exists(),'Use a new folder under an existing directory.')
        execute(target.parent,'gh','repo','clone',name,str(target))
        print('Cloned to',target)
        return
    path=Path(input('Local checkout folder > ').strip().strip('"')).resolve()
    repo,_=remote(path)
    print(repo,head(path)[0])
    if choice=='update':
        clean(path)
        branch,_=head(path)
        git(path,'pull','--ff-only','--no-rebase','origin','refs/heads/'+branch)
        print('Updated',head(path)[1])
    elif choice=='branch':
        name=branch_name('glimmer/'+input('New branch suffix > ').strip())
        create(path,name)
        print('Switched to',name)
    elif choice=='commit':
        print(commit(path,input('Commit message for files already staged in Git > ').strip()))
    elif choice=='push':
        print(publish(path))
    elif choice=='pr':
        print(pull_request(path,input('Base branch > ').strip(),input('Title > '),input('Description > ')))
    else:
        raise ValueError('Unknown operation.')

if __name__=='__main__':
    try:main()
    except (OSError,RuntimeError,ValueError,subprocess.SubprocessError) as exc:
        print(str(exc) if isinstance(exc,(RuntimeError,ValueError)) else 'Git operation interrupted. Check the branch before retrying.')
        raise SystemExit(1)
