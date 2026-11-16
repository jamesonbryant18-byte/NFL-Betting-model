import numpy as np
def ols(y,X,robust=False):
    X=np.column_stack([np.ones(len(y)),X]); b=np.linalg.solve(X.T@X,X.T@y); e=y-X@b
    XtXi=np.linalg.inv(X.T@X)
    if robust: V=XtXi@(X.T*(e**2))@X@XtXi*len(y)/(len(y)-X.shape[1])
    else: V=XtXi*(e@e)/(len(y)-X.shape[1])
    se=np.sqrt(np.diag(V)); return b,se,b/se
def logit(y,X,const=True,iters=50):
    X=np.column_stack([np.ones(len(y)),X]) if const else np.asarray(X).reshape(len(y),-1)
    b=np.zeros(X.shape[1])
    for _ in range(iters):
        p=1/(1+np.exp(-X@b)); W=p*(1-p); H=(X.T*W)@X; b=b+np.linalg.solve(H,X.T@(y-p))
    se=np.sqrt(np.diag(np.linalg.inv(H))); return b,se
