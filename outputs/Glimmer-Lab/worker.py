import sys,json,session
sys.argv=['session.py',*json.loads(sys.stdin.read())]
p=session.main()
print('RESULT_DIR '+str(p),flush=True)
