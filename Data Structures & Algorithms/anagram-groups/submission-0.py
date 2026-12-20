class Solution:
    def groupAnagrams(self, strs: List[str]) -> List[List[str]]:
        # dictionary with key sorted, stores the original, return the dictionary values.

        output = {}

        for s in strs:
            output["".join(sorted(s))] = output.get("".join(sorted(s)), []) + [s]
        
        return list(output.values())