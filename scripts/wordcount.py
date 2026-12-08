import re,sys
t=open(sys.argv[1]).read()
t=re.sub(r"```.*?```","",t,flags=re.S); t=re.sub(r"<!--.*?-->","",t,flags=re.S)
lines=[l for l in t.splitlines() if not l.strip().startswith(("|","![")) ]
t="\n".join(lines); t=re.sub(r"\[([^\]]*)\]\([^)]*\)",r"\1",t)
print(len(re.findall(r"[A-Za-z0-9][\w'’.,%$-]*",t)))
