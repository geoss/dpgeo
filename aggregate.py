import numpy as np
import geohash

def gethashcount(alistofgeohashes):
    values, counts = np.unique(alistofgeohashes, return_counts=True)
    # plain str and int keep repr() readable by eval() under numpy 2
    hashcount = dict(zip(map(str, values), map(int, counts)))
    return hashcount

def getmergedhashsum(ahashstring, dictofhashcounts):
    # prefix match: a substring match would also count unrelated hashes that
    # merely contain ahashstring somewhere inside them
    res = dict(filter(lambda item: item[0].startswith(ahashstring), dictofhashcounts.items()))
    newtot = sum(res.values())
    return newtot

def gettoosmallhashes(dictofhashcounts, size :int):
    toosmallhashes = dict(filter(lambda item: item[1] < size, dictofhashcounts.items()))
    toosmallhashlist = list(toosmallhashes.keys())
    return toosmallhashlist

def getbiggerhashes(toosmallhashlist):
    biggerhashes = set([anitem[:-1] for anitem in toosmallhashlist])
    return biggerhashes

def checkhashcount(hashcount, size):
    if min(hashcount.values()) < size:
        return True
    else:
        return False

def deletesubhashes(biggerhashlist, originalhashlist):
    for abighash in biggerhashlist:
        dellist = list(k for k, v in originalhashlist.items() if k.startswith(abighash))
        for i in dellist:
            originalhashlist.pop(i)

def getpopulatedneighbors(ahash, hashcount :dict, cornersonly :bool = False):
    '''
    utility function to return the neighbors of a hash that have population
    :param ahash:
    :param hashcount
    :param cornersonly returns populated diagional neighbors
    :return: dict of populated neighbors
    '''

    if cornersonly == False:
        theneighbors = geohash.neighbors(ahash, 'rook')
        neighborsize = {}
        for i in list(theneighbors.values()):
            try:
                neighborsize.update({i: hashcount[i]})
            except KeyError:
                pass
        return neighborsize
    if cornersonly == True:
        corners = ["ne", "se", "sw", "nw"]
        theneighbors = geohash.neighbors(ahash, 'queen')
        neighborsize = {}
        for adir in corners:
            cornerhash = theneighbors[adir]
            try:
                neighborsize.update({cornerhash: hashcount[cornerhash]})
            except KeyError:
                pass
        return neighborsize

def isintoosmallhashes(ahash, toosmallhashes):
    '''
    check if a hash is in the too small list
    :param ahash:
    :param toosmallhashes:
    :return:
    '''
    return ahash in toosmallhashes

def aggregatebyhashprecision(size, hashcount):
    '''
    grows too small hashes by dropping precision
    :param size:
    :param hashcount:
    :return:
    '''
    hashindexer = -1
    while checkhashcount(hashcount, size):
        toosmallhashes = gettoosmallhashes(hashcount, size)
        biggerhashes = list(getbiggerhashes(toosmallhashes))
        mergedhashsum = [getmergedhashsum(abiggerhash, hashcount) for abiggerhash in biggerhashes]
        bignewhashdict = dict(zip(biggerhashes, mergedhashsum))
        deletesubhashes(biggerhashes, hashcount)
        hashcount.update(bignewhashdict)
        hashindexer = hashindexer - 1
    return hashcount