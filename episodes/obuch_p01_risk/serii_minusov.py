# exact P(longest losing streak >= k) in n independent trades, loss prob q
def p(q,n,k):
    st=[0.0]*k; st[0]=1.0; hit=0.0
    for _ in range(n):
        new=[0.0]*k
        for r,pr in enumerate(st):
            new[0]+=pr*(1-q)
            if r+1>=k: hit+=pr*q
            else: new[r+1]+=pr*q
        st=new
    return hit
for wr,n,k in [(.4,100,7),(.4,100,10),(.4,200,10),(.5,100,7)]:
    print(wr,n,k,round(p(1-wr,n,k)*100,1))
