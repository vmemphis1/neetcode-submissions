class Solution:

    def encode(self, strs: List[str]) -> str:
        code = ""
        for s in strs:
            l = len(s)
            code += f"{l}#" + s
        
        return code

    def decode(self, s: str) -> List[str]:
        i = 0
        output = []
        while i < len(s):
            length = ""
            while s[i] != "#":
                length += s[i]
                i += 1
            i += 1
            l = i + int(length)

            temp = ""
            while i < l:
                temp += s[i]
                i += 1
            
            output.append(temp)
        
        return output
