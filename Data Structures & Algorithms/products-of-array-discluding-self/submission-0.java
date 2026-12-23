class Solution {
    public int[] productExceptSelf(int[] nums) {
        /* list of products to the left and list of products to the right.
        * multiply them together. o(n) time and o(n) space
        */
        int n = nums.length;
        int[] res = new int[n];

        int prefix = 1;
        for (int i = 0; i < n; i++) {
            res[i] = prefix;
            prefix *= nums[i];
        }
        int suffix = 1;
        for (int i = n - 1; i >= 0; i--) {
            res[i] *= suffix;
            suffix *= nums[i];
        }
        return res;
    }
}  
