# hash_aggregator_poc
Geohasphes provide a mechanism to rapidly partition space at a fixed scale.  That is one can rapidly aggregate events to 
a hash using well understood and widely used algorithms.  However, the real word does not operate at a fixed scale.  Lets 
imagine we want to create a heatmap od violent crimes using a geohash.  A six digit geohash might contain a dozens of crimes 
in a dense urban area but in a low density rural are most hashes would have 0, or maybe 1, event (crime) within them.

We have developed a **privacy preserving** gehoashing approach that allows one to specify a minimum number of events per
hash.  Hash sizes are adjusted using one of three mechanisms to ensure that every hash has a minimum number of cases.  
That is, in our crime example, we can ensure that every reporting unit (geohash) has some minimum number of crimes so 
that one cannot exactly pinpoint where a given crime occurred.

More detailed documentation coming right now we include three methods:
1.  **Hash Pruning**: a simple approach that drops precison until all hashes meet a user specificed minimum threshold.
2.  **Hash Filling**: keeps precision fixed and merges adjacent hashes until a minimum threshold is reached.
3.  **Hash Reverse Percolation**: Start with large hashes and add sub hashes that meet threshold.

*Noise Injection*
Following the differential privacy methods devloped by the USCB we plan to add methods for injecting Laplacian noise 
pre/post hashing to further ensure privacy.
