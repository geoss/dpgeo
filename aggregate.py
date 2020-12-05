import numpy as np
import geohash

def gethashcount(alistofgeohashes):
    values, counts = np.unique(alistofgeohashes, return_counts=True)
    hashcount = dict(zip(values, counts))
    return hashcount

def getmergedhashsum(ahashstring, dictofhashcounts):
    res = dict(filter(lambda item: ahashstring in item[0], dictofhashcounts.items()))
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
        dellist = list(k for k, v in originalhashlist.items() if abighash in k)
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
        theneighbors = geohash.neighbours(ahash, 'rook')
        neighborsize = {}
        for i in list(theneighbors.values()):
            try:
                neighborsize.update({i: hashcount[i]})
            except KeyError:
                pass
        return neighborsize
    if cornersonly == True:
        corners = ["ne", "se", "sw", "nw"]
        theneighbors = geohash.neighbours(ahash, 'queen')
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


def mergeneighbor(ahash, sizethreshold :int, hashcount :dict, toosmallhashes :list):
    '''
    iterate over neighbors
    :param ahash:
    :param hashcount
    :param sizethreshold:
    :return:
    '''
    mergecandidates = getpopulatedneighbors(ahash, hashcount)
    try:
        mergedsize = hashcount[ahash]
    except:
        mergedsize = 0
    sortedcandidates = dict(sorted(mergecandidates.items(), key=lambda x: x[1], reverse=True))
    mergedhashes = [ahash]
    if isintoosmallhashes(ahash, toosmallhashes):
        toosmallhashes.remove(ahash)
    for k, v in sortedcandidates.items():
        mergedhashes.append(k)
        mergedsize = v + mergedsize
        #removed merged records from hashcount, too smallhashes
        hashcount.pop(k)
        if isintoosmallhashes(k, toosmallhashes):
            toosmallhashes.remove(k)
        if mergedsize > sizethreshold:
            return {'hashes': mergedhashes, 'size': mergedsize}
    #add in diagionals
    mergecandidates = getpopulatedneighbors(ahash, hashcount, cornersonly=True)
    sortedcandidates = dict(sorted(mergecandidates.items(), key=lambda x: x[1], reverse=True))
    for k, v in sortedcandidates.items():
        mergedhashes.append(k)
        mergedsize = v + mergedsize
        #removed merged records from hashcount, too smallhashes
        hashcount.pop(k)
        if isintoosmallhashes(k, toosmallhashes):
            toosmallhashes.remove(k)
        if mergedsize > sizethreshold:
            return {'hashes': mergedhashes, 'size': mergedsize}
    #add in all unpopulated neighbors
    allneighbors = geohash.neighbours(ahash, "queen")
    mergedhashes = list(set(mergedhashes) | set(allneighbors.values()))
    for aneigh in mergedhashes:
        mergeneighbor(aneigh, sizethreshold, hashcount, toosmallhashes)
    print("this is bad, don't want to see this")
    return {'hashes': mergedhashes, 'size': mergedsize}