class Solution:
    def topKFrequent(self, nums: List[int], k: int) -> List[int]:
        # minheap, remove smallest sum once len > k

        import heapq
        from collections import Counter

        count = Counter(nums)

        heap = []

        for num in count:
            heapq.heappush(heap, (count[num], num))
        
            if len(heap) > k:
                heapq.heappop(heap)

        
        output = []
        for num in heap:
            output.append(num[1])

        return output