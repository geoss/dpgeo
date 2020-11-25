import numpy as np

def gethashcount(alistofgeohashes):
    values, counts = np.unique(alistofgeohashes, return_counts=True)
    hashcount = dict(zip(values, counts))
    return hashcount

def getmergedhashsum(ahashstring, dictofhashcounts):
    res = dict(filter(lambda item: ahashstring in item[0], dictofhashcounts.items()))
    newtot = sum(res.values())
    hashestoremove = res.keys()
    return newtot, hashestoremove

def gettoosmallhashes(dictofhashcounts, size :int):
    toosmallhashes = dict(filter(lambda item: item[1] < size, dictofhashcounts.items()))
    toosmallhashlist = toosmallhashes.keys()
    return toosmallhashlist

def getbiggerhashes(toosmallhashlist):
    biggerhashes = set([anitem[:-1] for anitem in toosmallhashlist])
    return biggerhashes

def checkhashcount(hashcount, size):
    if min(hashcount.values()) < size:
        return True
    else:
        return False
