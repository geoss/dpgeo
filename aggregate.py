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


def mergeneighbor(ahash, sizethreshold :int, hashcount :dict, toosmallhashes :list):
    '''
    iterate over neighbors and aggregates.
    recursion not working.
    if able to assemble neighbors to achieve threshold return mergelit and True
    else return mergelist and false
    updates too small hashes
    :param ahash:
    :param hashcount
    :param sizethreshold:
    :return:
    '''
    toosmallremovelist = []
    hashcountremovelist = []
    mergecandidates = getpopulatedneighbors(ahash, hashcount)
    toosmallhashesmergelist = []
    try:
        mergedsize = hashcount[ahash]
    except:
        mergedsize = 0
    sortedcandidates = dict(sorted(mergecandidates.items(), key=lambda x: x[1], reverse=True))
    mergedhashes = [ahash]
    if ahash in toosmallhashes:
        toosmallremovelist.append(ahash)
    for k, v in sortedcandidates.items():
        mergedhashes.append(k)
        mergedsize = v + mergedsize
        #removed merged records from hashcount, too smallhashes
        #hashcount.pop(k)
        hashcountremovelist.append(k)
        if ahash in toosmallhashes:
            #toosmallhashes.remove(k)
            toosmallremovelist.append(k)
        if mergedsize > sizethreshold:
            #hashcount.pop(ahash)
            hashcountremovelist.append(ahash)
            for i in mergedhashes:
                hashcountremovelist.append(i)
            return {'hashes': mergedhashes, 'size': mergedsize}, True, toosmallremovelist, hashcountremovelist, toosmallhashesmergelist
    #add in diagionals
    mergecandidates = getpopulatedneighbors(ahash, hashcount, cornersonly=True)
    sortedcandidates = dict(sorted(mergecandidates.items(), key=lambda x: x[1], reverse=True))
    for k, v in sortedcandidates.items():
        mergedhashes.append(k)
        mergedsize = v + mergedsize
        #removed merged records from hashcount, too smallhashes
        #hashcount.pop(k)
        hashcountremovelist.append(k)
        if ahash in toosmallhashes:
            #toosmallhashes.remove(k)
            toosmallremovelist.append(k)
        if mergedsize > sizethreshold:
            #hashcount.pop(ahash)
            hashcountremovelist.append(ahash)
            return {'hashes': mergedhashes, 'size': mergedsize}, True, toosmallremovelist, hashcountremovelist, toosmallhashesmergelist
    #add in all unpopulated neighbors
    allneighbors = geohash.neighbors(ahash, "queen")
    mergedhashes = list(set(mergedhashes) | set(allneighbors.values()))
    #Tail recrusiuon is breaking in python hiting recursion limit
    #for aneigh in mergedhashes:
    #    mergeneighbor(aneigh, sizethreshold, hashcount, toosmallhashes)
    #print("this is bad, don't want to see this")
    if isintoosmallhashes(ahash, toosmallhashes):
        #toosmallhashes.remove(ahash)
        toosmallremovelist.append(ahash)
    hashcountremovelist.append(ahash)
    #hashcount.pop(ahash)
    toosmallhashesmergelist.append({'hashes': mergedhashes, 'size': mergedsize})
    toosmallremovelist = list(set(toosmallremovelist))
    hashcountremovelist = list(set(hashcountremovelist))
    return None, False, toosmallremovelist, hashcountremovelist, toosmallhashesmergelist