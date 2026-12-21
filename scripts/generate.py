#!/usr/bin/env python3
"""
每日算法题网站生成脚本
================================
用法：
  python generate.py           # 选择今日题目并生成 HTML
  python generate.py --bank    # 只从本地题库选
  python generate.py --api     # 只从 LeetCode API 选
  python generate.py --dry-run # 预览但不写入文件
  python generate.py --slug=two-sum  # 指定题目 slug
"""

import json
import re
import sys
import os
from pathlib import Path
from datetime import date, datetime
from argparse import ArgumentParser
from typing import Optional

# 项目根目录
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
DOCS = ROOT / "docs"
ARCHIVE = DOCS / "archive"
DATA = ROOT / "data"
TEMPLATES = ROOT / "templates"
# 候选题库：LeetCode 前 200 题（frontendId 1..200）。选题从这个池里去重轮换。
POOL_FILE = DATA / "problem_pool.json"

# 题型 → CSS class 映射
TYPE_CLASS_MAP = {
    "前缀和+哈希": "prefix-hash",
    "固定滑窗最值": "sliding-fixed",
    "可变滑窗": "sliding-var",
    "单调栈": "mono-stack",
    "链表指针": "linked-list",
    "设计题": "design",
    "二维DP": "dp",
    "一维DP": "dp",
    "树后序递归": "tree",
    "树前序递归": "tree",
    "树层序BFS": "tree",
    "树分治": "tree",
    "并查集": "union-find",
    "网格搜索": "grid",
    "拓扑排序": "topo",
    "排序+双指针": "two-pointer",
    "双指针": "two-pointer",
    "BST验证": "bst",
    "BST恢复": "bst",
    "哈希表": "hash",
    "二分查找": "binary-search",
    "中心扩展": "center-expand",
    "字符串模拟": "string-sim",
    "数学模拟": "math-sim",
    "回溯": "backtrack",
    "图BFS": "graph-bfs",
    "栈": "stack",
    "堆（优先队列）": "heap",
    "数组原地哈希": "inplace-hash",
    "贪心": "greedy",
    "矩阵操作": "matrix",
    "区间合并": "interval",
    "位运算": "bit",
    "桶排序": "bucket-sort",
    "摩尔投票": "boyer-moore",
}

# ─── Variable Semantics Data for Core Problem Types ───
# Each entry follows COACH-VAR-SEMANTICS.md structure

VAR_SEMANTICS_DATA = {
    "subarray-sum-equals-k": {
        "type": "前缀和+哈希",
        "difficulty": "中等",
        "frontend_id": "560",
        "title": "和为 K 的子数组",
        "time_complexity": "O(n)",
        "space_complexity": "O(n)",
        "description": """<p>给你一个整数数组 <code>nums</code> 和一个整数 <code>k</code>，请你统计并返回该数组中和为 <code>k</code> 的<b>连续子数组</b>的个数。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [1,1,1], k = 2</div>
    <div class="example-output">输出：2</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [1,2,3], k = 3</div>
    <div class="example-output">输出：2</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>pre</code></td><td>int</td><td><b>定义</b>：扫到当前位置的前缀和<br><b>维护</b>：每轮后 pre = sum(nums[0..i])<br><b>更新</b>：当扫过 nums[i] 时，pre += nums[i]</td></tr>
    <tr><td><code>cnt[s]</code></td><td>map&lt;int,int&gt;</td><td><b>定义</b>：历史上前缀和为 s 的出现次数<br><b>维护</b>：每轮后 cnt 中 pre 的计数已加 1<br><b>更新</b>：统计完 ans 后 cnt[pre]++</td></tr>
    <tr><td><code>ans</code></td><td>int</td><td><b>定义</b>：和为 k 的连续子数组个数<br><b>维护</b>：累计所有满足 pre[r] - pre[l-1] = k 的 (l,r) 对数<br><b>更新</b>：每轮 ans += cnt[pre - k]</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先写暴力：枚举 (l,r)，算 sum(l..r) 是否为 k，O(n²)。</p>
<p class="thinking-step">2. 重复在哪里？每个 r 都在重复找「哪些 l 可行」。</p>
<p class="thinking-step">3. 我想把「找 l」变成查表：pre[r] - pre[l-1] = k → pre[l-1] = pre[r] - k。</p>
<p class="thinking-step">4. 所以扫到 r 时，只要知道历史上 pre[r]-k 出现几次即可。</p>""",
        "code_steps": """<p class="code-step">1. <code>cnt[0] = 1</code> （空前缀，对应左端点在 index=0 之前）</p>
<p class="code-step">2. 遍历 <code>nums</code>，更新 <code>pre += nums[i]</code></p>
<p class="code-step">3. <code>ans += cnt[pre - k]</code> （查历史中有多少合法左端点）</p>
<p class="code-step">4. <code>cnt[pre]++</code> （将当前前缀和记入历史，<b>必须在统计 ans 之后</b>）</p>""",
        "code_python": """class Solution:
    def subarraySum(self, nums: list[int], k: int) -> int:
        # cnt[s]：历史上前缀和等于 s 的出现次数
        cnt = {0: 1}  # 空前缀 pre=0 已出现 1 次
        pre = 0       # 扫到当前位置的前缀和
        ans = 0       # 和为 k 的连续子数组个数

        for x in nums:
            pre += x
            # pre[r] - pre[l-1] = k  =>  查 pre-k 历史出现几次
            ans += cnt.get(pre - k, 0)
            # 必须把当前 pre 记入历史；若先 cnt[pre]++ 再统计，会多算含当前点的子数组
            cnt[pre] = cnt.get(pre, 0) + 1

        return ans""",
        "code_cpp": """class Solution {
public:
    int subarraySum(vector<int>& nums, int k) {
        // cnt[s]：历史上前缀和等于 s 的出现次数
        unordered_map<int, int> cnt;
        // 空前缀 pre=0 已出现 1 次，对应左端点在 index 0 之前的子数组
        cnt[0] = 1;

        int pre = 0;  // 扫到当前位置的前缀和
        int ans = 0;  // 和为 k 的连续子数组个数

        for (int x : nums) {
            pre += x;
            // pre[r] - pre[l-1] = k  =>  pre[l-1] = pre - k
            // 查历史上 pre-k 出现几次，即有多少个合法左端点
            ans += cnt[pre - k];
            // 必须把当前 pre 记入历史；若先 cnt[pre]++ 再统计，会多算含当前点的子数组
            cnt[pre]++;
        }
        return ans;
    }
};
// 时间 O(n)，空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 顺序错误：必须先 <code>ans += cnt[pre-k]</code>，再 <code>cnt[pre]++</code>，否则会把当前点也算进去。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记 <code>cnt[0]=1</code>：空前缀的计数至关重要，否则从 index=0 开始的合法子数组会被漏掉。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 把「连续子数组」误当「组合求和」：本题是统计连续段的个数，不需要回溯或 DP。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：k=0 且有零元素</div>
    <code>nums = [0,0,0], k = 0 → 输出 6（空前缀 + 各种组合）</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：全部元素都是正数但和为 k</div>
    <code>nums = [1,2,3], k = 6 → 输出 1（[1,2,3]）</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：单元素数组</div>
    <code>nums = [5], k = 5 → 输出 1</code>
</div>""",
    },

    "sliding-window-maximum": {
        "type": "固定滑窗最值",
        "difficulty": "困难",
        "frontend_id": "239",
        "title": "滑动窗口最大值",
        "time_complexity": "O(n)",
        "space_complexity": "O(k)",
        "description": """<p>给你一个整数数组 <code>nums</code>，有一个大小为 <code>k</code> 的滑动窗口从数组的最左侧移动到最右侧。你只可以看到在滑动窗口内的 <code>k</code> 个数字。滑动窗口每次只向右移动一位。返回 <b>滑动窗口中的最大值</b>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [1,3,-1,-3,5,3,6,7], k = 3</div>
    <div class="example-output">输出：[3,3,5,5,6,7]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>dq</code></td><td>deque&lt;int&gt;</td><td><b>定义</b>：候选最大值下标队列（值单调递减）<br><b>维护</b>：队首始终是当前窗口的最大值下标<br><b>更新</b>：入队时弹出所有 ≤ nums[i] 的旧元素；窗口右移时若队首滑出窗口则弹出</td></tr>
    <tr><td><code>i - k + 1</code></td><td>int</td><td><b>定义</b>：当前窗口的左边界下标<br><b>维护</b>：随 i 递增<br><b>更新</b>：每轮右移窗口时 +1</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力法：对每个窗口遍历找最大值，O(nk)。问题：k 接近 n 时太慢。</p>
<p class="thinking-step">2. 重复劳动在哪？相邻窗口共享 k-1 个元素，只有一个出队一个入队。每次重新扫太浪费。</p>
<p class="thinking-step">3. 我需要一个能快速获取最大值、支持滑动更新的结构 → 单调队列：维护候选最大值的递减序列。</p>
<p class="thinking-step">4. 单调队列的妙处：新元素入队时，比它小的「旧元素」永远不可能成为答案，直接弹出。队首一定最大。</p>""",
        "code_steps": """<p class="code-step">1. 初始化双端队列 <code>dq</code>（存下标）</p>
<p class="code-step">2. 遍历 <code>nums</code>，先弹出窗口外元素：<code>while dq[0] <= i - k: dq.popleft()</code></p>
<p class="code-step">3. 维护单调递减：<code>while dq and nums[dq[-1]] <= nums[i]: dq.pop()</code></p>
<p class="code-step">4. <code>dq.append(i)</code>（新下标入队）</p>
<p class="code-step">5. 当 <code>i >= k-1</code>（窗口形成），<code>ans.append(nums[dq[0]])</code></p>""",
        "code_python": """from collections import deque

class Solution:
    def maxSlidingWindow(self, nums: list[int], k: int) -> list[int]:
        dq = deque()  # 存下标，值单调递减
        ans = []

        for i in range(len(nums)):
            # 1. 弹出滑出窗口的下标
            if dq and dq[0] <= i - k:
                dq.popleft()

            # 2. 维护单调递减：弹出所有 ≤ nums[i] 的旧元素
            while dq and nums[dq[-1]] <= nums[i]:
                dq.pop()

            # 3. 新下标入队
            dq.append(i)

            # 4. 窗口形成后，队首就是当前窗口最大值
            if i >= k - 1:
                ans.append(nums[dq[0]])

        return ans""",
        "code_cpp": """class Solution {
public:
    vector<int> maxSlidingWindow(vector<int>& nums, int k) {
        deque<int> dq;  // 存下标，值单调递减
        vector<int> ans;

        for (int i = 0; i < nums.size(); i++) {
            // 1. 弹出滑出窗口的下标
            if (!dq.empty() && dq.front() <= i - k)
                dq.pop_front();

            // 2. 维护单调递减：弹出所有 <= nums[i] 的旧元素
            while (!dq.empty() && nums[dq.back()] <= nums[i])
                dq.pop_back();

            // 3. 新下标入队
            dq.push_back(i);

            // 4. 窗口形成后，队首就是当前窗口最大值
            if (i >= k - 1)
                ans.push_back(nums[dq.front()]);
        }
        return ans;
    }
};
// 时间 O(n)，空间 O(k)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 弹出顺序：必须先弹出窗口外元素（<code>dq[0] <= i-k</code>），再维护单调性。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 维护单调性要用 <code><=</code> 而非 <code><</code>：遇到相等值也要弹出旧元素，保证队首是「最近」的最大值（虽然不影响本题结果，但更规范）。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记窗口还没形成时不能记录答案：只有当 <code>i >= k-1</code> 时才把队首加入结果。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：k=1</div>
    <code>nums = [1,-1,2], k = 1 → 输出 [1,-1,2]（每个窗口就是单个元素）</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：k=n</div>
    <code>nums = [3,1,2], k = 3 → 输出 [3]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：单调递减数组</div>
    <code>nums = [5,4,3,2,1], k = 3 → 输出 [5,4,3]</code>
</div>""",
    },

    "minimum-window-substring": {
        "type": "可变滑窗",
        "difficulty": "困难",
        "frontend_id": "76",
        "title": "最小覆盖子串",
        "time_complexity": "O(m+n)",
        "space_complexity": "O(|Σ|)",
        "description": """<p>给你一个字符串 <code>s</code>、一个字符串 <code>t</code>。返回 <code>s</code> 中涵盖 <code>t</code> 所有字符的最小子串。如果 <code>s</code> 中不存在涵盖 <code>t</code> 所有字符的子串，则返回空字符串 <code>""</code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：s = "ADOBECODEBANC", t = "ABC"</div>
    <div class="example-output">输出："BANC"</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>need[c]</code></td><td>map&lt;char,int&gt;</td><td><b>定义</b>：目标串 t 对字符 c 的需求次数<br><b>维护</b>：不变量，初始化为 t 的字符频率<br><b>更新</b>：不更新</td></tr>
    <tr><td><code>window[c]</code></td><td>map&lt;char,int&gt;</td><td><b>定义</b>：当前窗口内字符 c 的计数<br><b>维护</b>：随窗口滑动实时反映窗口内容<br><b>更新</b>：窗口右扩时 window[c]++，左缩时 window[c]--</td></tr>
    <tr><td><code>valid</code></td><td>int</td><td><b>定义</b>：已满足需求的字符种类数<br><b>维护</b>：每轮后 valid = 满足 window[c] >= need[c] 的字符 c 的数量<br><b>更新</b>：当 window[c] 刚好等于 need[c]（从 < 变成 =）时 valid++</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：枚举所有子串检查是否覆盖 t。要滑动窗口就必须回答「可行」（cover）→「比长度」。</p>
<p class="thinking-step">2. 右指针 r 扩张到覆盖为止，一旦覆盖就尝试收左指针 l 缩到最短。</p>
<p class="thinking-step">3. 需要 O(1) 判断是否覆盖，所以引入计数表 need/window 和 valid 计数。</p>
<p class="thinking-step">4. 当 valid == distinct_chars_in_t 时，当前窗口 [l,r) 是一个可行解，尝试缩小 l 找更短。</p>""",
        "code_steps": """<p class="code-step">1. 统计 <code>need</code>：遍历 t，对每个字符 need[c]++</p>
<p class="code-step">2. 右指针 <code>r</code> 扩张：window[s[r]]++，若 window[s[r]] == need[s[r]] 则 valid++</p>
<p class="code-step">3. 当 <code>valid == len(need)</code>（全部满足），循环收缩左指针：更新答案，window[s[l]]--，若 window[s[l]] < need[s[l]] 则 valid--，l++</p>
<p class="code-step">4. 返回最短子串或空串</p>""",
        "code_python": """from collections import Counter

class Solution:
    def minWindow(self, s: str, t: str) -> str:
        need = Counter(t)
        need_types = len(need)
        window = Counter()
        valid = 0
        l = 0
        start, min_len = 0, float('inf')

        for r in range(len(s)):
            c = s[r]
            window[c] += 1
            if window[c] == need[c]:
                valid += 1

            while valid == need_types:
                if r - l + 1 < min_len:
                    start, min_len = l, r - l + 1

                d = s[l]
                if window[d] == need[d]:
                    valid -= 1
                window[d] -= 1
                l += 1

        return s[start:start+min_len] if min_len != float('inf') else ''""",
        "code_cpp": """class Solution {
public:
    string minWindow(string s, string t) {
        unordered_map<char, int> need, window;
        for (char c : t) need[c]++;

        int valid = 0;
        int l = 0, start = 0, min_len = INT_MAX;

        for (int r = 0; r < s.size(); r++) {
            char c = s[r];
            window[c]++;
            if (need.count(c) && window[c] == need[c])
                valid++;

            while (valid == need.size()) {
                if (r - l + 1 < min_len) {
                    start = l;
                    min_len = r - l + 1;
                }
                char d = s[l];
                if (need.count(d) && window[d] == need[d])
                    valid--;
                window[d]--;
                l++;
            }
        }
        return min_len == INT_MAX ? "" : s.substr(start, min_len);
    }
};
// 时间 O(m+n)，空间 O(|Σ|)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> valid 计数逻辑：必须 window[c] <b>刚好等于</b> need[c] 时才 valid++，超过不算（否则重复字符会虚增 valid）。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 收缩时更新顺序：先判断 window[d]==need[d] 再 window[d]--，和扩张时顺序相同。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 返回空串的判断：min_len 仍是 INF 说明从未形成合法窗口。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：s 和 t 相同</div>
    <code>s = "ABC", t = "ABC" → 输出 "ABC"</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：t 比 s 长</div>
    <code>s = "A", t = "AB" → 输出 ""</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：t 有重复字符</div>
    <code>s = "AAB", t = "AA" → 输出 "AA"</code>
</div>""",
    },

    "trapping-rain-water": {
        "type": "单调栈",
        "difficulty": "困难",
        "frontend_id": "42",
        "title": "接雨水",
        "time_complexity": "O(n)",
        "space_complexity": "O(n)",
        "description": """<p>给定 <code>n</code> 个非负整数表示每个宽度为 <code>1</code> 的柱子的高度图，计算按此排列的柱子，下雨之后能接多少雨水。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：height = [0,1,0,2,1,0,1,3,2,1,2,1]</div>
    <div class="example-output">输出：6</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>st</code></td><td>stack&lt;int&gt;</td><td><b>定义</b>：存下标，栈内高度单调递减<br><b>维护</b>：栈底到栈顶对应的高度严格递减<br><b>更新</b>：当前高度 >= 栈顶高度时弹出栈顶并结算雨水；然后将当前下标压入</td></tr>
    <tr><td><code>mid</code></td><td>int</td><td><b>定义</b>：被弹出的低谷位置（即栈顶）<br><b>维护</b>：每次弹出时取值<br><b>更新</b>：st.pop() 得到</td></tr>
    <tr><td><code>left</code></td><td>int</td><td><b>定义</b>：弹出后新栈顶，作为接雨水的左边界<br><b>维护</b>：mid 弹出后 st.top()（若栈非空）<br><b>更新</b>：结算宽度 = i - left - 1</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 问题本质：每根柱子能接多少水 = min(左边最高, 右边最高) - 自身高度。</p>
<p class="thinking-step">2. 双指针法（按列算）：维护 leftMax / rightMax，谁小就处理谁那侧的柱子。</p>
<p class="thinking-step">3. 单调栈法（按行算）：遇到一个上升的柱子，它和左侧柱子形成的「凹槽」可以存水。</p>
<p class="thinking-step">4. 每次弹出时，以 mid 为底，left 和 i 为两壁，高度差 × 宽度就是这层的水量。</p>""",
        "code_steps": """<p class="code-step">1. 初始化空栈 <code>st</code>，<code>ans = 0</code></p>
<p class="code-step">2. 遍历 <code>height</code>，当前高度 >= 栈顶高度时循环结算</p>
<p class="code-step">3. <code>mid = st.pop()</code>（谷底），若栈非空则 <code>left = st[-1]</code></p>
<p class="code-step">4. <code>h = min(height[left], height[i]) - height[mid]</code>，<code>w = i - left - 1</code></p>
<p class="code-step">5. <code>ans += h * w</code>，最后 <code>st.append(i)</code></p>""",
        "code_python": """class Solution:
    def trap(self, height: list[int]) -> int:
        st = []  # 单调递减栈，存下标
        ans = 0

        for i in range(len(height)):
            while st and height[i] >= height[st[-1]]:
                mid = st.pop()
                if not st:
                    break
                left = st[-1]
                h = min(height[left], height[i]) - height[mid]
                w = i - left - 1
                ans += h * w
            st.append(i)

        return ans

# 双指针优化版（O(1) 空间）：
class Solution:
    def trap(self, height: list[int]) -> int:
        l, r = 0, len(height) - 1
        left_max = right_max = 0
        ans = 0
        while l < r:
            left_max = max(left_max, height[l])
            right_max = max(right_max, height[r])
            if left_max < right_max:
                ans += left_max - height[l]
                l += 1
            else:
                ans += right_max - height[r]
                r -= 1
        return ans""",
        "code_cpp": """class Solution {
public:
    int trap(vector<int>& height) {
        stack<int> st;  // 单调递减栈，存下标
        int ans = 0;

        for (int i = 0; i < height.size(); i++) {
            while (!st.empty() && height[i] >= height[st.top()]) {
                int mid = st.top(); st.pop();
                if (st.empty()) break;
                int left = st.top();
                int h = min(height[left], height[i]) - height[mid];
                int w = i - left - 1;
                ans += h * w;
            }
            st.push(i);
        }
        return ans;
    }
};
// 时间 O(n)，空间 O(n)
// 双指针优化版可达 O(1) 空间""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 单调栈要求 <code>height[i] >= height[st[-1]]</code>（而非 >）：相等时也要弹出，否则会重复计算。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 弹出 mid 后栈为空：说明当前柱子高过所有左侧柱，无法形成凹槽，直接 break。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 双指针法只适用于算「每列能接多少」，单调栈法算「每行（水平层）能接多少」——两种思路完全不同。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单调递增</div>
    <code>height = [1,2,3,4] → 输出 0（无凹槽）</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：V 形</div>
    <code>height = [3,0,3] → 输出 3</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：空数组</div>
    <code>height = [] → 输出 0</code>
</div>""",
    },

    "reverse-linked-list": {
        "type": "链表指针",
        "difficulty": "简单",
        "frontend_id": "206",
        "title": "反转链表",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>给你单链表的头节点 <code>head</code> ，请你反转链表，并返回反转后的链表。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：head = [1,2,3,4,5]</div>
    <div class="example-output">输出：[5,4,3,2,1]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>pre</code></td><td>ListNode*</td><td><b>定义</b>：已反转部分的头节点<br><b>维护</b>：始终指向已反转链表的首节点<br><b>更新</b>：每轮 pre = cur（cur 被接入反转链表头部）</td></tr>
    <tr><td><code>cur</code></td><td>ListNode*</td><td><b>定义</b>：当前正在处理的节点<br><b>维护</b>：指向原链表中下一个待反转的节点<br><b>更新</b>：每轮 cur = nxt（移到下一个）</td></tr>
    <tr><td><code>nxt</code></td><td>ListNode*</td><td><b>定义</b>：cur 的原后继（改指针前先保存，防断链）<br><b>维护</b>：每轮保存 cur.next<br><b>更新</b>：nxt = cur.next（在 cur.next 被改写之前）</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 直观想法：我需要把每个节点的 next 指针反过来指向前一个节点。</p>
<p class="thinking-step">2. 关键问题：改了 cur.next 之后，我就找不到原来的下一个节点了——所以在改之前必须用 nxt 保存。</p>
<p class="thinking-step">3. 初始状态：第 0 个位置是 null（pre = None），第 1 个是 head（cur = head）。</p>
<p class="thinking-step">4. 循环结束后 pre 就指向了新的头节点（原链表的尾）。</p>""",
        "code_steps": """<p class="code-step">1. <code>pre = None, cur = head</code></p>
<p class="code-step">2. 循环：<code>nxt = cur.next</code>（保存后继，防断链）</p>
<p class="code-step">3. <code>cur.next = pre</code>（反转指针）</p>
<p class="code-step">4. <code>pre = cur; cur = nxt</code>（两指针前移）</p>
<p class="code-step">5. 返回 <code>pre</code></p>""",
        "code_python": """# Definition for singly-linked list.
# class ListNode:
#     def __init__(self, val=0, next=None):
#         self.val = val
#         self.next = next

class Solution:
    def reverseList(self, head: Optional[ListNode]) -> Optional[ListNode]:
        pre = None  # 已反转部分的头节点
        cur = head  # 当前正在处理的节点

        while cur:
            nxt = cur.next  # 先保存后继，防断链
            cur.next = pre  # 反转指针
            pre = cur       # pre 前移
            cur = nxt       # cur 前移

        return pre""",
        "code_cpp": """class Solution {
public:
    ListNode* reverseList(ListNode* head) {
        ListNode* pre = nullptr;  // 已反转部分的头节点
        ListNode* cur = head;     // 当前正在处理的节点

        while (cur) {
            ListNode* nxt = cur->next;  // 先保存后继，防断链
            cur->next = pre;            // 反转指针
            pre = cur;                  // pre 前移
            cur = nxt;                  // cur 前移
        }
        return pre;
    }
};
// 时间 O(n)，空间 O(1)
// 递归版：reverseList(head.next) 后 head.next.next = head; head.next = null;""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 顺序！必须先 <code>nxt = cur.next</code> 保存，再修改 <code>cur.next</code>。反过来就会「断链」——丢失后续所有节点。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 返回值是 <code>pre</code> 不是 <code>cur</code>：循环结束时 cur 是 None，pre 才是新头。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 空链表 / 单节点：while 直接跳过，返回 pre（null 或 head），行为正确。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空链表</div>
    <code>head = null → 输出 null</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单节点</div>
    <code>head = [1] → 输出 [1]</code>
</div>""",
    },

    "reverse-linked-list-ii": {
        "type": "链表指针",
        "difficulty": "中等",
        "frontend_id": "92",
        "title": "反转链表 II",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>给你单链表的头指针 <code>head</code> 和两个整数 <code>left</code> 和 <code>right</code>，其中 <code>left &lt;= right</code>。请你反转从位置 <code>left</code> 到位置 <code>right</code> 的链表节点，返回反转后的链表。</p>
<p>位置从 1 开始计数。例如 <code>left=2, right=4</code> 表示反转第 2、3、4 号节点。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：head = [1,2,3,4,5], left = 2, right = 4</div>
    <div class="example-output">输出：[1,4,3,2,5]</div>
    <p>反转第 2～4 号节点（2→3→4 变为 4→3→2），第 1、5 号节点不动。</p>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：head = [5], left = 1, right = 1</div>
    <div class="example-output">输出：[5]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>dummy</code></td><td>ListNode*</td><td><b>定义</b>：哨兵节点，<code>dummy.next = head</code><br><b>维护</b>：始终挂在链表最前，方便 <code>left=1</code> 时仍有「前驱」<br><b>更新</b>：创建后不再改，最后返回 <code>dummy.next</code></td></tr>
    <tr><td><code>prev</code></td><td>ListNode*</td><td><b>定义</b>：待反转区间 <strong>左侧紧邻的前驱</strong>（第 <code>left-1</code> 号节点）<br><b>维护</b>：头插法中，每次被拔出的节点都插到 <code>prev.next</code> 之后<br><b>更新</b>：先走 <code>left-1</code> 步定位；反转循环内 <code>prev</code> 不动，只改 <code>prev.next</code></td></tr>
    <tr><td><code>cur</code></td><td>ListNode*</td><td><b>定义</b>：原区间起点（第 <code>left</code> 号节点），反转后将成为区间尾<br><b>维护</b>：整个头插过程中 <code>cur</code> 指针<strong>不移动</strong>，始终指向「将要变成尾巴」的那个节点<br><b>更新</b>：定位后固定；每轮把 <code>cur.next</code> 拔出来头插，<code>cur</code> 仍指向同一节点</td></tr>
    <tr><td><code>nxt</code></td><td>ListNode*</td><td><b>定义</b>：每轮从 <code>cur</code> 后面拔出的节点（<code>cur.next</code>）<br><b>维护</b>：被头插到 <code>prev</code> 之后，成为新区间头<br><b>更新</b>：每轮 <code>nxt = cur.next</code>，改链后 <code>nxt</code> 接到 <code>prev.next</code> 位置</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：把 <code>[left, right]</code> 区间节点值取出来，反转后再填回去——可行但多用了数组，且要额外处理指针。</p>
<p class="thinking-step">2. 重复劳动：若先整体反转再反转两侧，要三次反转，边界 <code>left=1</code> 时前驱不好找。</p>
<p class="thinking-step">3. 优化：设 <code>prev</code> 为第 <code>left-1</code> 个节点；在 <code>[left, right]</code> 内用<strong>头插法</strong>——反复把 <code>cur</code> 的下一个节点拔下来，插到 <code>prev</code> 后面。执行 <code>right-left</code> 次后，区间恰好反转，且 <code>prev</code> 仍连着区间外的前段。</p>
<p class="thinking-step">4. 与「全链表反转」对比：全反转时 <code>cur</code> 不断前移；这里 <code>cur</code> 钉在左端点，只动它后面的节点，前段链表不用重新遍历拼接。</p>""",
        "code_steps": """<p class="code-step">1. <code>dummy = ListNode(0, head)</code>，<code>prev = dummy</code></p>
<p class="code-step">2. <code>prev</code> 向前走 <code>left - 1</code> 步，停在区间左边界的前驱</p>
<p class="code-step">3. <code>cur = prev.next</code>（区间第一个节点，反转后变尾）</p>
<p class="code-step">4. 循环 <code>right - left</code> 次头插：<code>nxt = cur.next</code> → <code>cur.next = nxt.next</code> → <code>nxt.next = prev.next</code> → <code>prev.next = nxt</code></p>
<p class="code-step">5. 返回 <code>dummy.next</code></p>""",
        "code_python": """# Definition for singly-linked list.
# class ListNode:
#     def __init__(self, val=0, next=None):
#         self.val = val
#         self.next = next

class Solution:
    def reverseBetween(self, head: Optional[ListNode], left: int, right: int) -> Optional[ListNode]:
        dummy = ListNode(0, head)
        prev = dummy
        for _ in range(left - 1):
            prev = prev.next

        cur = prev.next  # 区间左端点，头插后成为区间尾

        for _ in range(right - left):
            nxt = cur.next           # 待头插的节点
            cur.next = nxt.next      # 从 cur 后摘下 nxt
            nxt.next = prev.next     # nxt 指向当前区间头
            prev.next = nxt          # nxt 成为新区间头

        return dummy.next""",
        "code_cpp": """class Solution {
public:
    ListNode* reverseBetween(ListNode* head, int left, int right) {
        ListNode dummy(0, head);
        ListNode* prev = &dummy;
        for (int i = 0; i < left - 1; ++i) {
            prev = prev->next;
        }

        ListNode* cur = prev->next;  // 区间左端点，头插后成为区间尾

        for (int i = 0; i < right - left; ++i) {
            ListNode* nxt = cur->next;
            cur->next = nxt->next;
            nxt->next = prev->next;
            prev->next = nxt;
        }
        return dummy.next;
    }
};
// 时间 O(n)，空间 O(1)
// 也可用：先找区间首尾，区间内标准三指针反转，再拼接前后段""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 头插循环次数是 <code>right - left</code> 而不是 <code>right - left + 1</code>：<code>cur</code> 本身已在区间内，只需把后面 <code>right-left</code> 个节点依次拔到前面。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 头插四步顺序不能乱：必须先 <code>cur.next = nxt.next</code> 再改 <code>nxt.next</code>，否则可能断链或成环。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> <code>left=1</code> 时若没有 <code>dummy</code>，<code>prev</code> 无处安放；用哨兵后统一处理。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：区间长度为 1</div>
    <code>head=[5], left=1, right=1 → [5]（循环 0 次）</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：反转整条链</div>
    <code>head=[1,2,3], left=1, right=3 → [3,2,1]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：区间在尾部</div>
    <code>head=[1,2,3,4,5], left=4, right=5 → [1,2,3,5,4]</code>
</div>""",
    },

    "restore-ip-addresses": {
        "type": "回溯",
        "difficulty": "中等",
        "frontend_id": "93",
        "title": "复原 IP 地址",
        "time_complexity": "O(1)（至多 4 段、每段至多 3 种切分长度，与 |s|≤20 有常数上界；不计输出规模）",
        "space_complexity": "O(1)（递归深度 ≤ 4，不计输出）",
        "description": """<p><strong>有效 IP 地址</strong> 正好由四个整数（每个整数位于 <code>0</code> 到 <code>255</code> 之间组成，且不能含有前导 <code>0</code>），整数之间用 <code>'.'</code> 分隔。</p>
<p>例如：<code>"0.1.2.201"</code> 和 <code>"192.168.1.1"</code> 是 <strong>有效</strong> IP 地址，但是 <code>"0.011.255.245"</code>、<code>"192.168.1.312"</code> 是 <strong>无效</strong> IP 地址。</p>
<p>给定一个只包含数字的字符串 <code>s</code>，用以表示一个 IP 地址，返回所有可能的<strong>有效 IP 地址</strong>，这些地址可以通过在 <code>s</code> 中插入 <code>'.'</code> 来形成。你 <strong>不能</strong> 重新排序或删除 <code>s</code> 中的任何数字。你可以按 <strong>任意</strong> 顺序返回答案。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：s = "25525511135"</div>
    <div class="example-output">输出：["255.255.11.135","255.255.111.35"]</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：s = "0000"</div>
    <div class="example-output">输出：["0.0.0.0"]</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：s = "101023"</div>
    <div class="example-output">输出：["1.0.10.23","1.0.102.3","10.1.0.23","10.10.2.3","101.0.2.3"]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>segments</code></td><td>list&lt;str&gt;</td><td><b>定义</b>：当前已切出的 IP 段（尚未加点拼接）<br><b>维护</b>：DFS 每确定一段合法子串就 <code>append</code>，回溯时 <code>pop</code><br><b>更新</b>：长度达到 4 且 <code>start == len(s)</code> 时，用 <code>'.'.join(segments)</code> 写入答案</td></tr>
    <tr><td><code>start</code></td><td>int</td><td><b>定义</b>：下一段在 <code>s</code> 中的起始下标（含）<br><b>维护</b>：每选定长度为 <code>len</code> 的一段后，子问题从 <code>start + len</code> 继续<br><b>更新</b>：初始为 0；每成功切一段则前进；与 <code>len(s)</code> 对齐时才能收集四段解</td></tr>
    <tr><td><code>seg</code></td><td>str</td><td><b>定义</b>：本轮尝试从 <code>s[start:]</code> 截取的长度为 1～3 的候选段<br><b>维护</b>：仅当通过合法性校验才进入递归<br><b>更新</b>：每轮 <code>for length in 1..3</code> 生成；非法（前导零、&gt;255、越界）直接 <code>continue</code></td></tr>
    <tr><td><code>ans</code></td><td>list&lt;str&gt;</td><td><b>定义</b>：所有合法的四段 IP 字符串<br><b>维护</b>：只在「恰好 4 段且用完整个 <code>s</code>」时追加<br><b>更新</b>：中途三段、或四段但还剩字符，均不收集</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：在 <code>s</code> 的相邻字符间插入 3 个点，共有 C(n-1,3) 种切法，每种检查四段是否都在 0～255 且无前导零——思路对，但要把「切法枚举」写清楚。</p>
<p class="thinking-step">2. 重复在哪里？很多切法在第一段就非法（如 <code>"01"</code>、<code>"256"</code>），却仍会继续枚举后面段的组合，浪费分支。</p>
<p class="thinking-step">3. 关键转化：按<strong>从左到右顺序</strong>切四段，每段只可能是 1～3 个字符；用 <code>segments</code> 记录已切段，<code>start</code> 表示下一段起点——子问题变成「在 <code>s[start:]</code> 里再切 <code>4 - len(segments)</code> 段」。</p>
<p class="thinking-step">4. 合法性一眼判断：<code>len(seg)&gt;1 and seg[0]=='0'</code> 非法；<code>int(seg)&gt;255</code> 非法；还剩 <code>k</code> 段时，剩余字符数必须在 <code>[k, 3k]</code> 之间，否则剪枝。</p>
<p class="thinking-step">5. 例 <code>s="25525511135"</code>：第一段只能试 <code>"2"</code>/<code>"25"</code>/<code>"255"</code>，选 <code>"255"</code> 后递归；最终得到 <code>255.255.11.135</code> 与 <code>255.255.111.35</code> 两条合法路径。</p>""",
        "code_steps": """<p class="code-step">1. 初始化 <code>ans = []</code>，定义辅助函数 <code>valid(seg)</code>：长度 1～3、无前导零、数值 ≤ 255</p>
<p class="code-step">2. 定义 DFS <code>backtrack(start, segments)</code>：若 <code>len(segments) == 4</code>，当且仅当 <code>start == len(s)</code> 时把 <code>'.'.join(segments)</code> 加入 <code>ans</code>，然后返回</p>
<p class="code-step">3. 设还剩 <code>remain = 4 - len(segments)</code> 段；若剩余字符 <code>len(s)-start</code> 不在 <code>[remain, 3*remain]</code> 内，剪枝返回</p>
<p class="code-step">4. 对 <code>length</code> 从 1 到 3：取 <code>seg = s[start:start+length]</code>，越界或 <code>not valid(seg)</code> 则跳过</p>
<p class="code-step">5. <code>segments.append(seg)</code>，递归 <code>backtrack(start + length, segments)</code>，回溯 <code>segments.pop()</code></p>
<p class="code-step">6. 从 <code>backtrack(0, [])</code> 启动，返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def restoreIpAddresses(self, s: str) -> list[str]:
        ans: list[str] = []
        n = len(s)

        def valid(seg: str) -> bool:
            if len(seg) > 1 and seg[0] == "0":
                return False
            return 0 <= int(seg) <= 255

        def backtrack(start: int, segments: list[str]) -> None:
            if len(segments) == 4:
                if start == n:
                    ans.append(".".join(segments))
                return

            remain = 4 - len(segments)
            rest = n - start
            if rest < remain or rest > 3 * remain:
                return

            for length in range(1, 4):
                if start + length > n:
                    break
                seg = s[start : start + length]
                if not valid(seg):
                    continue
                segments.append(seg)
                backtrack(start + length, segments)
                segments.pop()

        backtrack(0, [])
        return ans""",
        "code_cpp": """class Solution {
public:
    vector<string> restoreIpAddresses(string s) {
        vector<string> ans;
        vector<string> segments;
        int n = s.size();

        auto valid = [](const string& seg) {
            if (seg.size() > 1 && seg[0] == '0') return false;
            int val = stoi(seg);
            return val >= 0 && val <= 255;
        };

        function<void(int)> dfs = [&](int start) {
            if ((int)segments.size() == 4) {
                if (start == n) {
                    ans.push_back(segments[0] + "." + segments[1] + "." +
                                  segments[2] + "." + segments[3]);
                }
                return;
            }
            int remain = 4 - (int)segments.size();
            int rest = n - start;
            if (rest < remain || rest > 3 * remain) return;

            for (int len = 1; len <= 3; ++len) {
                if (start + len > n) break;
                string seg = s.substr(start, len);
                if (!valid(seg)) continue;
                segments.push_back(seg);
                dfs(start + len);
                segments.pop_back();
            }
        };

        dfs(0);
        return ans;
    }
};
// 时间 O(1)（段数与每段长度有常数上界），空间 O(1) 递归栈""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 前导零：段 <code>"01"</code>、<code>"00"</code> 非法，但单字符 <code>"0"</code> 合法；必须写 <code>len(seg)&gt;1 and seg[0]=='0'</code>，不能只判断数值。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 四段未用完字符串：例如 <code>s="1111"</code> 切成四段 <code>1.1.1.1</code> 时 <code>start</code> 必须等于 <code>n</code>；若 <code>segments.size()==4</code> 但还有剩余字符，不能收集。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 段长超过 3：IP 每段最多三位；循环 <code>length</code> 只取 1～3，且 <code>int(seg)&gt;255</code> 时即使三位也要丢弃（如 <code>"256"</code>）。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：全零</div>
    <code>s = "0000" → ["0.0.0.0"]</code>（每段只能是单个 <code>0</code>）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：无解</div>
    <code>s = "111" → []</code>（至少 4 段、每段至少 1 字符，长度不足）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：示例 1</div>
    <code>s = "25525511135" → 两组解</code>，注意第三段可以是 <code>11</code> 或 <code>111</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：多解混合段长</div>
    <code>s = "101023" → 5 组解</code>，段长 1～3 混用
</div>""",
    },

    "binary-tree-inorder-traversal": {
        "type": "栈",
        "difficulty": "简单",
        "frontend_id": "94",
        "title": "二叉树的中序遍历",
        "time_complexity": "O(n)",
        "space_complexity": "O(n)（显式栈或递归栈，最坏链状树）",
        "description": """<p>给定一个二叉树的根节点 <code>root</code>，返回它的 <strong>中序</strong> 遍历结果。</p>
<p>中序遍历顺序为：<strong>左子树 → 根节点 → 右子树</strong>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：root = [1,null,2,3]</div>
    <div class="example-output">输出：[1,3,2]</div>
    <p style="color:var(--text-secondary);font-size:0.9rem;">说明：先走到最左 1，再访问根 3（在节点 2 的左子树），最后 2。</p>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：root = []</div>
    <div class="example-output">输出：[]</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：root = [1]</div>
    <div class="example-output">输出：[1]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>ans</code></td><td>list&lt;int&gt;</td><td><b>定义</b>：按中序收集的节点值序列<br><b>维护</b>：每「真正访问」一个节点时追加其 <code>val</code>（左子树已全部处理完毕之后）<br><b>更新</b>：从栈弹出节点或递归到根时 <code>append</code></td></tr>
    <tr><td><code>stk</code></td><td>stack&lt;TreeNode*&gt;</td><td><b>定义</b>：尚未完成中序的节点（其左链已下探、等待回溯后访问）<br><b>维护</b>：栈顶是「下一个要被访问（输出）的节点」<br><b>更新</b>：沿左子树一路 <code>push</code>；左无路可走时 <code>pop</code> 并输出，再转向右子树</td></tr>
    <tr><td><code>cur</code></td><td>TreeNode*</td><td><b>定义</b>：当前正在下探或刚处理完的节点指针<br><b>维护</b>：<code>cur</code> 非空时只负责向左深入；弹出栈顶后 <code>cur = cur.right</code> 继续中序右半段<br><b>更新</b>：初始 <code>root</code>；内层 <code>while cur</code> 中 <code>cur = cur.left</code>；每次弹出后 <code>cur = 弹出节点.right</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先写「定义式」暴力：中序就是 <code>inorder(left) + [root.val] + inorder(right)</code>，空树返回空——逻辑完全正确，一行递归就能过。</p>
<p class="thinking-step">2. 重复在哪里？递归隐式用系统栈保存「还没访问的根、还没走的右子树」；题目进阶要求迭代，就是把这条调用栈<strong>显式模拟</strong>出来。</p>
<p class="thinking-step">3. 迭代直觉：中序里任意节点，都要先把它<strong>左边整条链</strong>走完才能输出它——所以先一路向左，把路径上的节点压栈；左尽头时弹出栈顶（这就是下一个要输出的），再转去它的右子树重复。</p>
<p class="thinking-step">4. 例 <code>[1,null,2,3]</code>：从 1 压栈；弹出 1 输出；<code>cur=2</code>，压 2、再压 3；弹出 3 输出；弹出 2 输出 → <code>[1,3,2]</code>。</p>
<p class="thinking-step">5. 每个节点入栈、出栈各一次，时间 O(n)；栈深度最坏 O(n)（链状树）。</p>""",
        "code_steps": """<p class="code-step">1. 初始化 <code>ans = []</code>、<code>stk = []</code>、<code>cur = root</code></p>
<p class="code-step">2. 当 <code>cur</code> 非空或栈非空时循环：</p>
<p class="code-step">3. 内层 <code>while cur</code>：将 <code>cur</code> 压栈，<code>cur = cur.left</code>（一路向左）</p>
<p class="code-step">4. <code>cur = stk.pop()</code>，<code>ans.append(cur.val)</code>（访问根）</p>
<p class="code-step">5. <code>cur = cur.right</code>（转向右子树，继续中序）</p>
<p class="code-step">6. 返回 <code>ans</code>（递归写法：先左、再记值、再右，见代码注释）</p>""",
        "code_python": """class Solution:
    def inorderTraversal(self, root: TreeNode | None) -> list[int]:
        ans: list[int] = []
        stk: list[TreeNode] = []
        cur = root
        while cur or stk:
            while cur:
                stk.append(cur)
                cur = cur.left
            cur = stk.pop()
            ans.append(cur.val)
            cur = cur.right
        return ans

# 递归版（思路对照，面试可先写再改迭代）：
# def inorder(node):
#     if not node: return
#     inorder(node.left)
#     ans.append(node.val)
#     inorder(node.right)""",
        "code_cpp": """class Solution {
public:
    vector<int> inorderTraversal(TreeNode* root) {
        vector<int> ans;
        vector<TreeNode*> stk;
        TreeNode* cur = root;
        while (cur || !stk.empty()) {
            while (cur) {
                stk.push_back(cur);
                cur = cur->left;
            }
            cur = stk.back();
            stk.pop_back();
            ans.push_back(cur->val);
            cur = cur->right;
        }
        return ans;
    }
};
// 时间 O(n)，空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 弹出栈顶后忘记 <code>cur = cur.right</code>：会死循环或漏掉右子树，中序变成「只输出左链」。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 在压栈循环里就 <code>append</code> 节点值：那是前序（根在左走之前），中序必须在<strong>弹出</strong>时记录。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 空树 <code>root == nullptr</code>：外层 <code>while (cur || !stk.empty())</code> 应直接不进入，返回空数组，不要访问空指针。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空树</div>
    <code>root = [] → []</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单节点</div>
    <code>root = [1] → [1]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：只有左子树（链）</div>
    <code>root = [1,2,null,3] → [3,2,1]</code>（栈深度为树高）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：示例 1 右重</div>
    <code>root = [1,null,2,3] → [1,3,2]</code>
</div>""",
    },

    "binary-tree-preorder-traversal": {
        "type": "树前序递归",
        "difficulty": "简单",
        "frontend_id": "144",
        "title": "二叉树的前序遍历",
        "time_complexity": "O(n)",
        "space_complexity": "O(n)（显式栈或递归栈，最坏链状树）",
        "description": """<p>给你二叉树的根节点 <code>root</code>，返回它节点值的 <strong>前序</strong> 遍历。</p>
<p>前序遍历顺序为：<strong>根节点 → 左子树 → 右子树</strong>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：root = [1,null,2,3]</div>
    <div class="example-output">输出：[1,2,3]</div>
    <p style="color:var(--text-secondary);font-size:0.9rem;">说明：先访问根 1，再在右子树中前序得到 2、3。</p>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：root = [1,2,3,4,5,null,8,null,null,6,7,9]</div>
    <div class="example-output">输出：[1,2,4,5,6,7,3,8,9]</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：root = []</div>
    <div class="example-output">输出：[]</div>
</div>
<div class="example-block">
    <h4>示例 4</h4>
    <div class="example-input">输入：root = [1]</div>
    <div class="example-output">输出：[1]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>ans</code></td><td>list&lt;int&gt;</td><td><b>定义</b>：按前序收集的节点值序列<br><b>维护</b>：每「访问」一个节点时立即追加其 <code>val</code>（先于其子树）<br><b>更新</b>：递归到当前根时或从栈弹出节点时 <code>append</code></td></tr>
    <tr><td><code>stk</code></td><td>stack&lt;TreeNode*&gt;</td><td><b>定义</b>：尚未展开前序的节点（迭代写法下待输出根的子树）<br><b>维护</b>：栈顶是「下一个要被访问（输出）的节点」<br><b>更新</b>：<code>pop</code> 时输出并即将处理其子树；向栈压入<strong>先右后左</strong>，保证左子树先被弹出</td></tr>
    <tr><td><code>node</code></td><td>TreeNode*</td><td><b>定义</b>：当前正在访问的节点（递归参数或迭代弹出元素）<br><b>维护</b>：访问顺序上「根」先于其左右子树；递归中 <code>node</code> 为空则直接返回<br><b>更新</b>：迭代中每次 <code>node = stk.pop()</code>；递归中依次为 <code>node</code>、<code>node.left</code>、<code>node.right</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先写「定义式」暴力：前序就是 <code>[root.val] + preorder(left) + preorder(right)</code>，空树返回空——递归三行，逻辑与题面完全一致。</p>
<p class="thinking-step">2. 重复在哪里？每个节点做的事相同：记值、再分别处理左右子树；系统调用栈隐式保存「还没走的子树」，题目进阶要求用迭代把这层栈显式写出来。</p>
<p class="thinking-step">3. 迭代直觉：前序是「先根后子树」，所以从根入手，<strong>一遇到节点就先输出</strong>，再把尚未处理的子节点压栈；为保持「左先于右」，入栈顺序应是<strong>先压右、再压左</strong>。</p>
<p class="thinking-step">4. 例 <code>[1,null,2,3]</code>：压 1，弹出输出 1，压 2；弹出 2 输出，压 3；弹出 3 输出 → <code>[1,2,3]</code>。</p>
<p class="thinking-step">5. 每个节点恰好访问一次 O(n)；栈空间最坏 O(n)（向左或向右拉成的链）。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>root</code> 为空，直接返回 <code>[]</code></p>
<p class="code-step">2. 迭代：初始化 <code>ans = []</code>、<code>stk = [root]</code></p>
<p class="code-step">3. 当栈非空：<code>node = stk.pop()</code>，<code>ans.append(node.val)</code></p>
<p class="code-step">4. 若 <code>node.right</code> 非空，<code>stk.append(node.right)</code>；若 <code>node.left</code> 非空，<code>stk.append(node.left)</code>（左后入栈，先被处理）</p>
<p class="code-step">5. 返回 <code>ans</code>（递归：先记根，再 <code>preorder(left)</code>，再 <code>preorder(right)</code>）</p>""",
        "code_python": """class Solution:
    def preorderTraversal(self, root: TreeNode | None) -> list[int]:
        if not root:
            return []
        ans: list[int] = []
        stk: list[TreeNode] = [root]
        while stk:
            node = stk.pop()
            ans.append(node.val)
            if node.right:
                stk.append(node.right)
            if node.left:
                stk.append(node.left)
        return ans

# 递归版（与题面定义一一对应）：
# def dfs(node):
#     if not node: return
#     ans.append(node.val)
#     dfs(node.left)
#     dfs(node.right)""",
        "code_cpp": """class Solution {
public:
    vector<int> preorderTraversal(TreeNode* root) {
        vector<int> ans;
        if (!root) return ans;
        vector<TreeNode*> stk{root};
        while (!stk.empty()) {
            TreeNode* node = stk.back();
            stk.pop_back();
            ans.push_back(node->val);
            if (node->right) stk.push_back(node->right);
            if (node->left) stk.push_back(node->left);
        }
        return ans;
    }
};
// 时间 O(n)，空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 压栈顺序写反（先左后右）：栈后进先出，会导致右子树先被遍历，前序顺序错乱。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 把中序迭代的「一路向左再弹出」模板套到前序：前序应在<strong>入栈/弹出时立刻记录根</strong>，不是在「左走完」之后。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 未判断 <code>root == nullptr</code> 就向栈压入或访问，空树应返回空向量。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空树</div>
    <code>root = [] → []</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单节点</div>
    <code>root = [1] → [1]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：只有右子树链</div>
    <code>root = [1,null,2,null,3] → [1,2,3]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：示例 1</div>
    <code>root = [1,null,2,3] → [1,2,3]</code>
</div>""",
    },

    "binary-tree-postorder-traversal": {
        "type": "树后序递归",
        "difficulty": "简单",
        "frontend_id": "145",
        "title": "二叉树的后序遍历",
        "time_complexity": "O(n)",
        "space_complexity": "O(n)（显式栈或递归栈，最坏链状树）",
        "description": """<p>给你一棵二叉树的根节点 <code>root</code>，返回其节点值的 <strong>后序遍历</strong>。</p>
<p>后序遍历顺序为：<strong>左子树 → 右子树 → 根节点</strong>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：root = [1,null,2,3]</div>
    <div class="example-output">输出：[3,2,1]</div>
    <p style="color:var(--text-secondary);font-size:0.9rem;">说明：先遍历右子树 2、3，最后访问根 1。</p>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：root = [1,2,3,4,5,null,8,null,null,6,7,9]</div>
    <div class="example-output">输出：[4,6,7,5,2,9,8,3,1]</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：root = []</div>
    <div class="example-output">输出：[]</div>
</div>
<div class="example-block">
    <h4>示例 4</h4>
    <div class="example-input">输入：root = [1]</div>
    <div class="example-output">输出：[1]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>ans</code></td><td>list&lt;int&gt;</td><td><b>定义</b>：按后序收集的节点值序列<br><b>维护</b>：在当前节点的左右子树都已处理完毕后才追加其 <code>val</code><br><b>更新</b>：递归返回前或迭代判定「可弹出根」时 <code>append</code></td></tr>
    <tr><td><code>stk</code></td><td>stack&lt;TreeNode*&gt;</td><td><b>定义</b>：沿「先一路向左」压入的待处理节点；栈顶是当前路径上最深、且子树尚未完全展开的节点<br><b>维护</b>：栈顶要么是叶、要么其左右有一侧已处理完<br><b>更新</b>：入栈沿左子树延伸；不能继续左走时根据 <code>prev</code> 判定输出或转入右子树</td></tr>
    <tr><td><code>prev</code></td><td>TreeNode*</td><td><b>定义</b>：迭代中「上一个已输出（后序中已完成）」的节点<br><b>维护</b>：用于判断栈顶节点的右子树是否已访问过，避免同一根被输出两次或过早输出<br><b>更新</b>：每次成功 <code>ans.append(node.val)</code> 后置 <code>prev = node</code>；转向右子树前 <code>prev</code> 不变</td></tr>
    <tr><td><code>node</code></td><td>TreeNode*</td><td><b>定义</b>：递归中当前子树的根；迭代中多为栈顶待判定节点<br><b>维护</b>：后序语义下「根」一定晚于其左右子树被记录<br><b>更新</b>：递归依次为左、右再访根；迭代中经左链压栈或自栈顶弹出处理</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先写「定义式」暴力：后序就是 <code>postorder(left) + postorder(right) + [root.val]</code>，空树返回空——递归三行，与题面一致。</p>
<p class="thinking-step">2. 重复在哪里？每个节点仍是「先搞定左、再搞定右、最后记根」；若要迭代，难点是「根最后才输出」，不能像前序那样弹栈立刻打印。</p>
<p class="thinking-step">3. 单栈迭代直觉：沿路把左孩子压栈（类似中序的入栈阶段），栈顶若还能往左则继续压；否则看右子树——若右空或右就是刚处理完的 <code>prev</code>，说明左右都结束了，可以输出栈顶并弹出；否则转向右子树继续压左链。</p>
<p class="thinking-step">4. 例 <code>[1,null,2,3]</code>：压 1→2，栈顶 2 无左、右为 3→压 3；3 无子→输出 3，<code>prev=3</code>；栈顶 2 的右已是 prev→输出 2；栈顶 1 的右已是 prev→输出 1 → <code>[3,2,1]</code>。</p>
<p class="thinking-step">5. 另可选「双栈」：按「根→右→左」压入再整体反转即后序，与本页单栈+ <code>prev</code> 二选一即可；均为 O(n) 时间。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>root</code> 为空，直接返回 <code>[]</code></p>
<p class="code-step">2. 迭代：初始化 <code>ans = []</code>、<code>stk = []</code>、<code>prev = None</code>，<code>node = root</code></p>
<p class="code-step">3. 外层循环 <code>while node or stk</code>：若能向左则一路压栈；否则取栈顶，若右空或 <code>node.right is prev</code> 则输出并 <code>prev = node</code>、弹出；否则 <code>node = node.right</code> 进入右子树左链</p>
<p class="code-step">4. 返回 <code>ans</code>（递归：先 <code>postorder(left)</code>，再 <code>postorder(right)</code>，最后 <code>append(root.val)</code>）</p>""",
        "code_python": """class Solution:
    def postorderTraversal(self, root: TreeNode | None) -> list[int]:
        if not root:
            return []
        ans: list[int] = []
        stk: list[TreeNode] = []
        prev: TreeNode | None = None
        node = root
        while node or stk:
            while node:
                stk.append(node)
                node = node.left
            node = stk[-1]
            if not node.right or node.right is prev:
                ans.append(node.val)
                prev = stk.pop()
                node = None
            else:
                node = node.right
        return ans

# 递归版：dfs(node) → dfs(left); dfs(right); ans.append(node.val)""",
        "code_cpp": """class Solution {
public:
    vector<int> postorderTraversal(TreeNode* root) {
        vector<int> ans;
        if (!root) return ans;
        vector<TreeNode*> stk;
        TreeNode* prev = nullptr;
        TreeNode* node = root;
        while (node || !stk.empty()) {
            while (node) {
                stk.push_back(node);
                node = node->left;
            }
            node = stk.back();
            if (!node->right || node->right == prev) {
                ans.push_back(node->val);
                prev = node;
                stk.pop_back();
                node = nullptr;
            } else {
                node = node->right;
            }
        }
        return ans;
    }
};
// 时间 O(n)，空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 照搬前序「弹出即输出」：后序必须在左右子树都处理完才能输出根，否则会得到前序/乱序。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记 <code>prev</code> 判断：栈顶有右子树时会反复进入右子树却永不输出根，或死循环。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 输出根后仍把栈顶当作待访问的 <code>node</code> 继续往下走：应在输出后令 <code>node = nullptr</code>（或等价地只依赖下一次取栈顶）。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空树</div>
    <code>root = [] → []</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单节点</div>
    <code>root = [1] → [1]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：只有左子树链</div>
    <code>root = [1,2,null,3] → [3,2,1]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：示例 1</div>
    <code>root = [1,null,2,3] → [3,2,1]</code>
</div>""",
    },

    "lru-cache": {
        "type": "设计题",
        "difficulty": "中等",
        "frontend_id": "146",
        "title": "LRU 缓存",
        "time_complexity": "O(1) per operation",
        "space_complexity": "O(capacity)",
        "description": """<p>请你设计并实现一个满足 LRU（最近最少使用）缓存约束的数据结构。</p>
<p>实现 <code>LRUCache</code> 类：</p>
<ul>
<li><code>LRUCache(int capacity)</code> 以正整数作为容量初始化 LRU 缓存</li>
<li><code>int get(int key)</code> 如果关键字存在于缓存中则返回值，否则返回 -1</li>
<li><code>void put(int key, int value)</code> 插入或更新键值，超出容量则逐出最久未使用的</li>
</ul>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">LRUCache lRUCache = new LRUCache(2); lRUCache.put(1,1); lRUCache.put(2,2); lRUCache.get(1); lRUCache.put(3,3); lRUCache.get(2); lRUCache.put(4,4); lRUCache.get(1); lRUCache.get(3); lRUCache.get(4);</div>
    <div class="example-output">[null,null,null,1,null,-1,null,-1,3,4]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>cache[key]</code></td><td>map&lt;int, iterator&gt;</td><td><b>定义</b>：key 到链表节点的迭代器（用于 O(1) 定位）<br><b>维护</b>：与链表节点保持同步<br><b>更新</b>：put 时写入（或覆盖），淘汰时删除</td></tr>
    <tr><td><code>lst</code></td><td>双向链表</td><td><b>定义</b>：头部最新、尾部最旧的访问顺序<br><b>维护</b>：get/put 命中时移到头部<br><b>更新</b>：新节点插入头部，淘汰时删尾部</td></tr>
    <tr><td><code>cap</code></td><td>int</td><td><b>定义</b>：缓存容量上限<br><b>维护</b>：不变量<br><b>更新</b>：不更新</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 需求拆解：O(1) 查找 → 哈希表；O(1) 淘汰最旧的 → 有序结构；O(1) 更新访问时间 → 链表移动。</p>
<p class="thinking-step">2. 哈希 + 双向链表经典组合：哈希表存 key→节点迭代器，链表存访问顺序。</p>
<p class="thinking-step">3. get 时：查哈希 → 命中则移到链表头 → 返回值。</p>
<p class="thinking-step">4. put 时：更新则移到头；新增则插入头，超容量则删链表尾 + 删哈希。</p>""",
        "code_steps": """<p class="code-step">1. 维护 <code>dict&lt;int, iterator&gt; cache</code> + <code>list&lt;(int,int)&gt; lst</code>（Python）</p>
<p class="code-step">2. get(key)：若 key 在 cache 中，调 splice 移到头部，返回值</p>
<p class="code-step">3. put(key,value)：若存在则更新值并移到头部；否则插入头部</p>
<p class="code-step">4. 若插入后 len > cap，删除链表尾 + 删除 cache 中的对应 key</p>""",
        "code_python": """from collections import OrderedDict

# 方法一：OrderedDict（Python 内置，最简单）
class LRUCache:
    def __init__(self, capacity: int):
        self.cap = capacity
        self.cache = OrderedDict()

    def get(self, key: int) -> int:
        if key not in self.cache:
            return -1
        self.cache.move_to_end(key)
        return self.cache[key]

    def put(self, key: int, value: int) -> None:
        if key in self.cache:
            self.cache.move_to_end(key)
        self.cache[key] = value
        if len(self.cache) > self.cap:
            self.cache.popitem(last=False)

# 方法二：手动双向链表 + 哈希
class DLinkedNode:
    __slots__ = ('prev', 'next', 'key', 'value')
    def __init__(self, k=0, v=0):
        self.key = k; self.value = v
        self.prev = self.next = None

class LRUCache:
    def __init__(self, capacity: int):
        self.cap = capacity
        self.cache = {}
        self.head = DLinkedNode()
        self.tail = DLinkedNode()
        self.head.next = self.tail
        self.tail.prev = self.head

    def _remove(self, node):
        node.prev.next = node.next
        node.next.prev = node.prev

    def _add_to_head(self, node):
        node.next = self.head.next
        node.prev = self.head
        self.head.next.prev = node
        self.head.next = node

    def get(self, key: int) -> int:
        if key not in self.cache:
            return -1
        node = self.cache[key]
        self._remove(node)
        self._add_to_head(node)
        return node.value

    def put(self, key: int, value: int) -> None:
        if key in self.cache:
            node = self.cache[key]
            node.value = value
            self._remove(node)
            self._add_to_head(node)
        else:
            node = DLinkedNode(key, value)
            self.cache[key] = node
            self._add_to_head(node)
            if len(self.cache) > self.cap:
                removed = self.tail.prev
                self._remove(removed)
                del self.cache[removed.key]""",
        "code_cpp": """class LRUCache {
    int cap;
    list<pair<int, int>> lst;
    unordered_map<int, list<pair<int, int>>::iterator> cache;

public:
    LRUCache(int capacity) : cap(capacity) {}

    int get(int key) {
        auto it = cache.find(key);
        if (it == cache.end()) return -1;
        lst.splice(lst.begin(), lst, it->second);
        return it->second->second;
    }

    void put(int key, int value) {
        auto it = cache.find(key);
        if (it != cache.end()) {
            it->second->second = value;
            lst.splice(lst.begin(), lst, it->second);
            return;
        }
        if (cache.size() == cap) {
            int oldest_key = lst.back().first;
            lst.pop_back();
            cache.erase(oldest_key);
        }
        lst.emplace_front(key, value);
        cache[key] = lst.begin();
    }
};
// 每操作 O(1)，空间 O(capacity)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> Python 的 OrderedDict.move_to_end(key) 默认为 last=True（移到尾部当最新），要用来做 LRU 需确认语义。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 手动双向链表时：头尾 dummy 节点的连接不能忘，移节点时要同时更新前后节点的指针。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 覆盖值（key 已存在）时不要忘记移动位置——访问时间需要更新。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：capacity=1</div>
    <code>put(1,1) → put(2,2) → get(1) 返回 -1 → get(2) 返回 2</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：重复 put 同一 key</div>
    <code>put(1,1) → put(1,100) → get(1) 返回 100</code>
</div>""",
    },

    "edit-distance": {
        "type": "二维DP",
        "difficulty": "中等",
        "frontend_id": "72",
        "title": "编辑距离",
        "time_complexity": "O(mn)",
        "space_complexity": "O(mn) / O(n)",
        "description": """<p>给你两个单词 <code>word1</code> 和 <code>word2</code>，请返回将 <code>word1</code> 转换成 <code>word2</code> 所使用的最少操作数。你可以对一个单词进行如下三种操作：插入一个字符、删除一个字符、替换一个字符。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：word1 = "horse", word2 = "ros"</div>
    <div class="example-output">输出：3（horse → rorse → rose → ros）</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>dp[i][j]</code></td><td>int[][]</td><td><b>定义</b>：word1 的前 i 个字符变成 word2 的前 j 个字符的最少操作数<br><b>维护</b>：满足最优子结构：dp[i][j] = min(dp[i-1][j]+1, dp[i][j-1]+1, dp[i-1][j-1]+cost)<br><b>更新</b>：按 i/j 递增顺序计算，当 word1[i-1]==word2[j-1] 时 cost=0 否则 cost=1</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 两串问题 → 尝试「前 i 个」和「前 j 个」的子问题定义，自然导向二维 DP。</p>
<p class="thinking-step">2. 三种操作的意义：删除=跳过 word1 的字符（i-1, j）；插入=跳过 word2 的字符（i, j-1）；替换=同时消耗两个字符（i-1, j-1）。</p>
<p class="thinking-step">3. 字符相等时（word1[i-1]==word2[j-1]）不需要替换，直接继承 dp[i-1][j-1]。</p>
<p class="thinking-step">4. 边界：dp[i][0]=i（全删），dp[0][j]=j（全插）。</p>""",
        "code_steps": """<p class="code-step">1. <code>dp[i][0] = i, dp[0][j] = j</code>（边界初始化）</p>
<p class="code-step">2. 双重循环遍历 i,j，若 <code>word1[i-1]==word2[j-1]</code>：<code>dp[i][j] = dp[i-1][j-1]</code></p>
<p class="code-step">3. 否则：<code>dp[i][j] = 1 + min(dp[i-1][j], dp[i][j-1], dp[i-1][j-1])</code></p>
<p class="code-step">4. 返回 <code>dp[m][n]</code></p>""",
        "code_python": """class Solution:
    def minDistance(self, word1: str, word2: str) -> int:
        m, n = len(word1), len(word2)
        # dp[i][j]：word1 前 i 个 → word2 前 j 个的最少操作数
        dp = [[0] * (n + 1) for _ in range(m + 1)]

        for i in range(m + 1):
            dp[i][0] = i  # 全删
        for j in range(n + 1):
            dp[0][j] = j  # 全插

        for i in range(1, m + 1):
            for j in range(1, n + 1):
                if word1[i-1] == word2[j-1]:
                    dp[i][j] = dp[i-1][j-1]
                else:
                    dp[i][j] = 1 + min(
                        dp[i-1][j],    # 删除 word1[i-1]
                        dp[i][j-1],    # 插入 word2[j-1]
                        dp[i-1][j-1]   # 替换
                    )
        return dp[m][n]

# 空间优化到 O(n)：
class Solution:
    def minDistance(self, word1: str, word2: str) -> int:
        m, n = len(word1), len(word2)
        prev = list(range(n + 1))
        for i in range(1, m + 1):
            cur = [i] + [0] * n
            for j in range(1, n + 1):
                if word1[i-1] == word2[j-1]:
                    cur[j] = prev[j-1]
                else:
                    cur[j] = 1 + min(prev[j], cur[j-1], prev[j-1])
            prev = cur
        return prev[n]""",
        "code_cpp": """class Solution {
public:
    int minDistance(string word1, string word2) {
        int m = word1.size(), n = word2.size();
        vector<vector<int>> dp(m + 1, vector<int>(n + 1));

        for (int i = 0; i <= m; i++) dp[i][0] = i;
        for (int j = 0; j <= n; j++) dp[0][j] = j;

        for (int i = 1; i <= m; i++) {
            for (int j = 1; j <= n; j++) {
                if (word1[i-1] == word2[j-1])
                    dp[i][j] = dp[i-1][j-1];
                else
                    dp[i][j] = 1 + min({dp[i-1][j], dp[i][j-1], dp[i-1][j-1]});
            }
        }
        return dp[m][n];
    }
};
// 时间 O(mn)，空间 O(mn)，可优化到 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 边界初始化：dp[i][0]=i 不是默认的 0——从 word1 到空串需要 i 次删除。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 字符相等时是 dp[i-1][j-1]（无代价），不是 +1 再 min。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 三种操作（删插替）中「插入」对应 dp[i][j-1]，很多人这里搞反。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：一个为空</div>
    <code>word1 = "", word2 = "abc" → 输出 3（全部插入）</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：完全相同</div>
    <code>word1 = "abc", word2 = "abc" → 输出 0</code>
</div>""",
    },

    "lowest-common-ancestor-of-a-binary-tree": {
        "type": "树后序递归",
        "difficulty": "中等",
        "frontend_id": "236",
        "title": "二叉树的最近公共祖先",
        "time_complexity": "O(n)",
        "space_complexity": "O(n)",
        "description": """<p>给定一个二叉树, 找到该树中两个指定节点的最近公共祖先（LCA）。</p>
<p>最近公共祖先的定义为：「对于有根树 T 的两个节点 p、q，最近公共祖先表示为一个节点 x，满足 x 是 p、q 的祖先且 x 的深度尽可能大（一个节点也可以是它自己的祖先）。」</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">root = [3,5,1,6,2,0,8,null,null,7,4], p = 5, q = 1</div>
    <div class="example-output">输出：3</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>L</code></td><td>TreeNode*</td><td><b>定义</b>：左子树的递归返回值<br><b>维护</b>：若左子树包含 p 或 q 则返回该节点，否则返回 null<br><b>更新</b>：L = dfs(root.left, p, q)</td></tr>
    <tr><td><code>R</code></td><td>TreeNode*</td><td><b>定义</b>：右子树的递归返回值<br><b>维护</b>：若右子树包含 p 或 q 则返回该节点，否则返回 null<br><b>更新</b>：R = dfs(root.right, p, q)</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. LCA 的本质：从下往上找「第一个同时拥有 p 和 q 的节点」。</p>
<p class="thinking-step">2. 后序遍历：先拿到左右子树的结果，再决定当前节点是不是答案。</p>
<p class="thinking-step">3. 三种情况：(a) L 和 R 都非空 → root 就是 LCA；(b) 只有一个非空 → 把非空的传上去；(c) 都空 → 返回 null。</p>
<p class="thinking-step">4. 特殊：当前节点 == p 或 q 时直接返回自己（不必再看子树）。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>root == null or root == p or root == q</code>，返回 root</p>
<p class="code-step">2. <code>L = dfs(root.left)</code>，<code>R = dfs(root.right)</code></p>
<p class="code-step">3. 若 <code>L != null and R != null</code>，返回 root（此时 root 就是 LCA）</p>
<p class="code-step">4. 否则返回 <code>L or R</code>（把找到的 p/q 向上传）</p>""",
        "code_python": """class Solution:
    def lowestCommonAncestor(
        self, root: TreeNode, p: TreeNode, q: TreeNode
    ) -> TreeNode:
        if not root or root == p or root == q:
            return root

        L = self.lowestCommonAncestor(root.left, p, q)
        R = self.lowestCommonAncestor(root.right, p, q)

        if L and R:
            return root  # p 和 q 分别在左右子树中
        return L or R   # p 和 q 在同一个子树中，或都未找到""",
        "code_cpp": """class Solution {
public:
    TreeNode* lowestCommonAncestor(TreeNode* root, TreeNode* p, TreeNode* q) {
        if (!root || root == p || root == q)
            return root;

        TreeNode* L = lowestCommonAncestor(root->left, p, q);
        TreeNode* R = lowestCommonAncestor(root->right, p, q);

        if (L && R) return root;  // p 和 q 分别在左右子树
        return L ? L : R;         // p 和 q 在同一子树，或都未找到
    }
};
// 时间 O(n)，空间 O(n)（递归栈）""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 判断 L 和 R 都非空才返回 root——这是 LCA 的唯一判定条件，不要过早返回。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 当前节点等于 p 或 q 时直接返回当前节点：因为一个节点可以是自己的祖先。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> BST 版本（LC235）可以用值比较剪枝，普通二叉树必须遍历整棵树。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：p 是 q 的祖先</div>
    <code>root = [3,5,1,6,2,0,8,null,null,7,4], p = 5, q = 4 → 输出 5</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：p 和 q 相同</div>
    <code>p == q → 输出 p</code>
</div>""",
    },

    "number-of-provinces": {
        "type": "并查集",
        "difficulty": "中等",
        "frontend_id": "547",
        "title": "省份数量",
        "time_complexity": "O(n²·α(n)) 近似 O(n²)",
        "space_complexity": "O(n)",
        "description": """<p>有 <code>n</code> 个城市，其中一些彼此相连，另一些没有相连。如果城市 a 与 b 直接相连，且 b 与 c 直接相连，那么 a 与 c 间接相连。省份是一组直接或间接相连的城市。给你一个 n×n 的矩阵 <code>isConnected</code>，<code>isConnected[i][j]=1</code> 表示 i、j 直接相连。返回省份数量。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">isConnected = [[1,1,0],[1,1,0],[0,0,1]]</div>
    <div class="example-output">输出：2</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>fa[x]</code></td><td>int[]</td><td><b>定义</b>：元素 x 的父节点<br><b>维护</b>：初始 fa[x]=x（每个元素是一个独立的集合）<br><b>更新</b>：合并时 fa[find(x)] = find(y)</td></tr>
    <tr><td><code>find(x)</code></td><td>int</td><td><b>定义</b>：x 所属集合的代表元<br><b>维护</b>：路径压缩，返回 fa[x] 的代表元<br><b>更新</b>：递归 find(fa[x])，并 fa[x]=结果</td></tr>
    <tr><td><code>count</code></td><td>int</td><td><b>定义</b>：当前连通分量（省份）数量<br><b>维护</b>：初始 count=n<br><b>更新</b>：每次成功合并两个集合时 count--</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 问题是「连通分量计数」——天然适合并查集（Union-Find）。</p>
<p class="thinking-step">2. 并查集核心操作：find（找代表元+路径压缩）、union（合并两个集合）。</p>
<p class="thinking-step">3. 遍历邻接矩阵的上三角（i < j），如果 isConnected[i][j]=1 且 find(i) != find(j)，则合并，count--。</p>
<p class="thinking-step">4. 最终 count 就是省份数量。</p>""",
        "code_steps": """<p class="code-step">1. 初始化：<code>fa[i]=i</code>，<code>count=n</code></p>
<p class="code-step">2. 遍历 i < j：若 <code>isConnected[i][j]==1 and find(i)!=find(j)</code> 则合并</p>
<p class="code-step">3. 合并：<code>fa[find(i)] = find(j)</code>，<code>count--</code></p>
<p class="code-step">4. 返回 <code>count</code></p>""",
        "code_python": """class Solution:
    def findCircleNum(self, isConnected: list[list[int]]) -> int:
        n = len(isConnected)
        fa = list(range(n))
        count = n

        def find(x):
            if fa[x] != x:
                fa[x] = find(fa[x])
            return fa[x]

        for i in range(n):
            for j in range(i + 1, n):
                if isConnected[i][j] and find(i) != find(j):
                    fa[find(i)] = find(j)
                    count -= 1

        return count""",
        "code_cpp": """class Solution {
    vector<int> fa;
    int count;

    int find(int x) {
        if (fa[x] != x)
            fa[x] = find(fa[x]);
        return fa[x];
    }

public:
    int findCircleNum(vector<vector<int>>& isConnected) {
        int n = isConnected.size();
        fa.resize(n);
        iota(fa.begin(), fa.end(), 0);
        count = n;

        for (int i = 0; i < n; i++) {
            for (int j = i + 1; j < n; j++) {
                if (isConnected[i][j] && find(i) != find(j)) {
                    fa[find(i)] = find(j);
                    count--;
                }
            }
        }
        return count;
    }
};
// 时间 O(n²·α(n))，空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 合并前必须检查 find(i) != find(j)，否则会重复计数 count--。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 合并方向不重要（fa[find(i)]=find(j) 或反过来都可以）——没有按秩合并时尤其无所谓。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 只遍历上三角即可（i < j），因为矩阵对称且对角线都是 1（自连接）。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：全不连通</div>
    <code>isConnected = [[1,0,0],[0,1,0],[0,0,1]] → 输出 3</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：全连通</div>
    <code>isConnected = [[1,1,1],[1,1,1],[1,1,1]] → 输出 1</code>
</div>""",
    },

    "number-of-islands": {
        "type": "网格搜索",
        "difficulty": "中等",
        "frontend_id": "200",
        "title": "岛屿数量",
        "time_complexity": "O(mn)",
        "space_complexity": "O(mn)（DFS 栈）/ O(min(m,n))（BFS 队列）",
        "description": """<p>给你一个由 <code>'1'</code>（陆地）和 <code>'0'</code>（水）组成的二维网格，请你计算网格中岛屿的数量。岛屿总是被水包围，并且每座岛屿只能由水平方向和/或竖直方向上相邻的陆地连接形成。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">grid = [["1","1","1","1","0"],["1","1","0","1","0"],["1","1","0","0","0"],["0","0","0","0","0"]]</div>
    <div class="example-output">输出：1</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>grid[r][c]</code></td><td>char</td><td><b>定义</b>：当前位置的地形（'1'=未访问陆地, '0'=水 或 已访问）<br><b>维护</b>：访问陆地后置为 '0'（原地标记）<br><b>更新</b>：每次 DFS/BFS 进入时 grid[r][c] = '0'</td></tr>
    <tr><td><code>dirs</code></td><td>int[][]</td><td><b>定义</b>：四方向偏移量<br><b>维护</b>：不变量 <code>[(0,1),(0,-1),(1,0),(-1,0)]</code><br><b>更新</b>：不更新</td></tr>
    <tr><td><code>ans</code></td><td>int</td><td><b>定义</b>：岛屿总数<br><b>维护</b>：每次发现未访问陆地时 ans++<br><b>更新</b>：DFS/BFS 启动时 ans++</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 遍历每个格子，遇到 '1' 就启动一次 DFS/BFS 把整个岛「淹没」。</p>
<p class="thinking-step">2. 淹没操作：从该点出发向四个方向递归，把遇到的 '1' 都改成 '0'。</p>
<p class="thinking-step">3. 每启动一次淹没就 ans++，因为这说明发现了一个新岛屿。</p>
<p class="thinking-step">4. 原地修改 grid 代替 visited 数组，节省空间。</p>""",
        "code_steps": """<p class="code-step">1. 双重循环遍历 grid，遇到 '1' 时 ans++ 并启动 DFS</p>
<p class="code-step">2. DFS(r,c)：若越界或 grid[r][c] != '1'，直接返回</p>
<p class="code-step">3. <code>grid[r][c] = '0'</code>（标记已访问）</p>
<p class="code-step">4. 对四个方向递归 DFS</p>""",
        "code_python": """class Solution:
    def numIslands(self, grid: list[list[str]]) -> int:
        m, n = len(grid), len(grid[0])
        ans = 0

        def dfs(r, c):
            if r < 0 or r >= m or c < 0 or c >= n:
                return
            if grid[r][c] != '1':
                return
            grid[r][c] = '0'  # 淹没
            dfs(r + 1, c)
            dfs(r - 1, c)
            dfs(r, c + 1)
            dfs(r, c - 1)

        for r in range(m):
            for c in range(n):
                if grid[r][c] == '1':
                    ans += 1
                    dfs(r, c)

        return ans""",
        "code_cpp": """class Solution {
    int m, n;
public:
    int numIslands(vector<vector<char>>& grid) {
        m = grid.size(), n = grid[0].size();
        int ans = 0;
        for (int r = 0; r < m; r++) {
            for (int c = 0; c < n; c++) {
                if (grid[r][c] == '1') {
                    ans++;
                    dfs(grid, r, c);
                }
            }
        }
        return ans;
    }

    void dfs(vector<vector<char>>& grid, int r, int c) {
        if (r < 0 || r >= m || c < 0 || c >= n || grid[r][c] != '1')
            return;
        grid[r][c] = '0';
        dfs(grid, r + 1, c);
        dfs(grid, r - 1, c);
        dfs(grid, r, c + 1);
        dfs(grid, r, c - 1);
    }
};
// 时间 O(mn)，空间 O(mn)（递归栈）""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> DFS 越界检查必须在 grid[r][c] 检查之前，否则会越界访问。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 原地修改 grid 后要确认题目是否允许修改输入。如果不允许，需要额外 visited 数组。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> Java/C++ 递归可能栈溢出（特别大的岛屿），改用 BFS 或迭代栈。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空网格</div>
    <code>grid = [] → 输出 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：全是水</div>
    <code>grid = [["0","0"],["0","0"]] → 输出 0</code>
</div>""",
    },
    "course-schedule": {
        "type": "拓扑排序",
        "difficulty": "中等",
        "frontend_id": "207",
        "title": "课程表",
        "time_complexity": "O(V + E)",
        "space_complexity": "O(V + E)",
        "description": """<p>你这个学期必须选修 <code>numCourses</code> 门课程，记为 <code>0</code> 到 <code>numCourses - 1</code>。在选修某些课程之前需要一些先修课程。先修课程按数组 <code>prerequisites</code> 给出，其中 <code>prerequisites[i] = [a<sub>i</sub>, b<sub>i</sub>]</code>，表示如果要学习课程 <code>a<sub>i</sub></code> 则<b>必须先学习课程 b<sub>i</sub></b>。请你判断是否可能完成所有课程的学习？</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：numCourses = 2, prerequisites = [[1,0]]</div>
    <div class="example-output">输出：true</div>
    <div class="example-explain">先修关系：0 → 1，无环，可以学完。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：numCourses = 2, prerequisites = [[1,0],[0,1]]</div>
    <div class="example-output">输出：false</div>
    <div class="example-explain">0 和 1 互相依赖，形成环，无法完成。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>graph[u]</code></td><td>list&lt;int&gt;[]</td><td><b>定义</b>：先修图，边 b→a 表示学完 b 才能学 a<br><b>维护</b>：建图后不变，graph[b] 存所有依赖 b 的课程<br><b>更新</b>：遍历 prerequisites 时 graph[b].append(a)</td></tr>
    <tr><td><code>indeg[v]</code></td><td>int[]</td><td><b>定义</b>：课程 v 还剩多少门先修课未满足<br><b>维护</b>：每门课被「学完」时，其邻居 indeg--<br><b>更新</b>：建边 b→a 时 indeg[a]++；从队列弹出 u 时对每个 v∈graph[u] 执行 indeg[v]--</td></tr>
    <tr><td><code>queue</code></td><td>queue&lt;int&gt;</td><td><b>定义</b>：当前所有先修已满足、可以立即选修的课程<br><b>维护</b>：弹出学完的课程，把新满足条件的课程入队<br><b>更新</b>：初始化时入队所有 indeg==0 的课；每轮 indeg[v] 变 0 时 v 入队</td></tr>
    <tr><td><code>taken</code></td><td>int</td><td><b>定义</b>：已成功选修的课程数<br><b>维护</b>：每从队列弹出一门课 taken++<br><b>更新</b>：taken == numCourses 则无环，否则有环</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想：能不能学完所有课，等价于先修关系有没有形成环。</p>
<p class="thinking-step">2. 有环就永远卡在某个互相等待的圈子里，返回 false。</p>
<p class="thinking-step">3. 拓扑排序的思路：每次选一门「没有未满足先修」的课来学，学完就解锁后续课程。</p>
<p class="thinking-step">4. 用入度数组 + 队列（Kahn 算法）：indeg==0 的课先入队，弹出后给邻居 indeg--，新变 0 的再入队。</p>
<p class="thinking-step">5. 最终 taken == numCourses 说明所有课都排进了合法顺序，无环。</p>""",
        "code_steps": """<p class="code-step">1. 建图：对每条 [a,b]，添加边 b→a，indeg[a]++</p>
<p class="code-step">2. 将所有 indeg==0 的课程入队</p>
<p class="code-step">3. 循环：弹出 u，taken++，对 graph[u] 中每个 v 执行 indeg[v]--，若变 0 则入队</p>
<p class="code-step">4. 返回 taken == numCourses</p>""",
        "code_python": """class Solution:
    def canFinish(self, numCourses: int, prerequisites: list[list[int]]) -> bool:
        graph = [[] for _ in range(numCourses)]
        indeg = [0] * numCourses

        for a, b in prerequisites:
            graph[b].append(a)  # 先学 b，再学 a
            indeg[a] += 1

        queue = [i for i in range(numCourses) if indeg[i] == 0]
        taken = 0

        while queue:
            u = queue.pop()
            taken += 1
            for v in graph[u]:
                indeg[v] -= 1
                if indeg[v] == 0:
                    queue.append(v)

        return taken == numCourses""",
        "code_cpp": """class Solution {
public:
    bool canFinish(int numCourses, vector<vector<int>>& prerequisites) {
        vector<vector<int>> graph(numCourses);
        vector<int> indeg(numCourses, 0);

        for (auto& p : prerequisites) {
            int a = p[0], b = p[1];
            graph[b].push_back(a);
            indeg[a]++;
        }

        queue<int> q;
        for (int i = 0; i < numCourses; i++)
            if (indeg[i] == 0) q.push(i);

        int taken = 0;
        while (!q.empty()) {
            int u = q.front(); q.pop();
            taken++;
            for (int v : graph[u]) {
                if (--indeg[v] == 0)
                    q.push(v);
            }
        }
        return taken == numCourses;
    }
};
// 时间 O(V+E)，空间 O(V+E)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 建边方向搞反：prerequisites[i]=[a,b] 表示 b 是 a 的先修，应建边 b→a，不是 a→b。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 用 DFS 判环时状态要分三种（未访问/访问中/已完成），只分两种会漏判。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 有环时 Kahn 算法 taken &lt; numCourses，不能只检查队列是否为空就返回 true。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：无先修要求</div>
    <code>numCourses = 3, prerequisites = [] → true</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：自环</div>
    <code>numCourses = 1, prerequisites = [[0,0]] → false</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：长链无环</div>
    <code>numCourses = 4, prerequisites = [[1,0],[2,1],[3,2]] → true</code>
</div>""",
    },

    "3sum": {
        "type": "排序+双指针",
        "difficulty": "中等",
        "frontend_id": "15",
        "title": "三数之和",
        "time_complexity": "O(n²)",
        "space_complexity": "O(1)（不计排序）",
        "description": """<p>给你一个整数数组 <code>nums</code>，判断是否存在三元组 <code>[nums[i], nums[j], nums[k]]</code> 满足 <code>i != j</code>、<code>i != k</code> 且 <code>j != k</code>，同时还满足 <code>nums[i] + nums[j] + nums[k] == 0</code>。请你返回所有和为 0 且<b>不重复</b>的三元组。</p>
<p>注意：答案中不可以包含重复的三元组。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [-1,0,1,2,-1,-4]</div>
    <div class="example-output">输出：[[-1,-1,2],[-1,0,1]]</div>
    <div class="example-explain">nums[0] + nums[1] + nums[2] = (-1) + 0 + 1 = 0；nums[1] + nums[2] + nums[4] = 0 + 1 + (-1) = 0。不重复三元组是 [-1,0,1] 和 [-1,-1,2]。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [0,1,1]</div>
    <div class="example-output">输出：[]</div>
    <div class="example-explain">唯一可能的三元组和不为 0。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：nums = [0,0,0]</div>
    <div class="example-output">输出：[[0,0,0]]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：固定三元组中第一个数的位置（排序后最小值）<br><b>维护</b>：每轮 i 向右移动，跳过与前一个相同的 nums[i]<br><b>更新</b>：for i in range(n-2)，若 nums[i]==nums[i-1] 则 continue</td></tr>
    <tr><td><code>l</code></td><td>int</td><td><b>定义</b>：在 i 右侧区间内指向较小候选值的左指针<br><b>维护</b>：和太小时右移，找到答案后右移跳过重复<br><b>更新</b>：初始 l=i+1；sum&lt;0 时 l++；命中后 while nums[l]==nums[l-1] 则 l++</td></tr>
    <tr><td><code>r</code></td><td>int</td><td><b>定义</b>：在 i 右侧区间内指向较大候选值的右指针<br><b>维护</b>：和太大时左移，找到答案后左移跳过重复<br><b>更新</b>：初始 r=n-1；sum&gt;0 时 r--；命中后 while nums[r]==nums[r+1] 则 r--</td></tr>
    <tr><td><code>ans</code></td><td>list&lt;list&gt;</td><td><b>定义</b>：所有不重复的三元组答案<br><b>维护</b>：每当 nums[i]+nums[l]+nums[r]==0 时追加 [nums[i],nums[l],nums[r]]<br><b>更新</b>：命中后 l、r 同时内缩并各自跳过重复值</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先写暴力：三重循环枚举 (i,j,k)，判断和是否为 0，O(n³)，还要额外去重。</p>
<p class="thinking-step">2. 重复在哪里？固定一个数后，「在剩余数组里找两数之和为 -nums[i]」是经典子问题。</p>
<p class="thinking-step">3. 排序后，两数之和可以用双指针：和小了 l++，和大了 r--，O(n)。</p>
<p class="thinking-step">4. 外层固定 i，内层双指针找 complement = -nums[i]，整体 O(n²)。</p>
<p class="thinking-step">5. 去重关键：排序后，i、l、r 三个位置都要跳过与前一个相同的值，否则会输出重复三元组。</p>""",
        "code_steps": """<p class="code-step">1. 对 <code>nums</code> 升序排序</p>
<p class="code-step">2. 外层 <code>for i in range(n-2)</code>，若 <code>nums[i]==nums[i-1]</code> 则跳过（i 去重）</p>
<p class="code-step">3. 设 <code>l=i+1, r=n-1</code>，当 <code>l&lt;r</code> 时计算 <code>s=nums[i]+nums[l]+nums[r]</code></p>
<p class="code-step">4. <code>s&lt;0</code> 则 <code>l++</code>；<code>s&gt;0</code> 则 <code>r--</code>；<code>s==0</code> 则记录答案，l、r 内缩并各自跳过重复</p>
<p class="code-step">5. 返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def threeSum(self, nums: list[int]) -> list[list[int]]:
        nums.sort()
        n = len(nums)
        ans = []

        for i in range(n - 2):
            # 固定第一个数，跳过重复
            if i > 0 and nums[i] == nums[i - 1]:
                continue

            l, r = i + 1, n - 1
            while l < r:
                s = nums[i] + nums[l] + nums[r]
                if s < 0:
                    l += 1
                elif s > 0:
                    r -= 1
                else:
                    ans.append([nums[i], nums[l], nums[r]])
                    l += 1
                    r -= 1
                    # 跳过 l、r 侧的重复值
                    while l < r and nums[l] == nums[l - 1]:
                        l += 1
                    while l < r and nums[r] == nums[r + 1]:
                        r -= 1

        return ans""",
        "code_cpp": """class Solution {
public:
    vector<vector<int>> threeSum(vector<int>& nums) {
        sort(nums.begin(), nums.end());
        int n = nums.size();
        vector<vector<int>> ans;

        for (int i = 0; i < n - 2; i++) {
            // 固定第一个数，跳过重复
            if (i > 0 && nums[i] == nums[i - 1]) continue;

            int l = i + 1, r = n - 1;
            while (l < r) {
                int s = nums[i] + nums[l] + nums[r];
                if (s < 0) l++;
                else if (s > 0) r--;
                else {
                    ans.push_back({nums[i], nums[l], nums[r]});
                    l++; r--;
                    // 跳过 l、r 侧的重复值
                    while (l < r && nums[l] == nums[l - 1]) l++;
                    while (l < r && nums[r] == nums[r + 1]) r--;
                }
            }
        }
        return ans;
    }
};
// 时间 O(n²)，空间 O(1)（不计排序）""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记排序：不排序就无法用双指针单调移动，也无法方便地去重。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 只在一处去重：i、l、r 三个位置都可能产生重复三元组，三处都要跳过相同值。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 命中后忘记移动指针：找到一组答案后必须 l++、r--，否则会死循环在同一组 (l,r) 上。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：全零</div>
    <code>nums = [0,0,0] → [[0,0,0]]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：不足三个元素</div>
    <code>nums = [1,2] → []</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：大量重复值</div>
    <code>nums = [-1,-1,0,1,1] → [[-1,0,1]]（只输出一组）</code>
</div>""",
    },

    "3sum-closest": {
        "type": "排序+双指针",
        "difficulty": "中等",
        "frontend_id": "16",
        "title": "最接近的三数之和",
        "time_complexity": "O(n²)",
        "space_complexity": "O(1)（不计排序）",
        "description": """<p>给你一个长度为 <code>n</code> 的整数数组 <code>nums</code> 和一个目标值 <code>target</code>。请你从 <code>nums</code> 中选出三个在<b>不同下标位置</b>的整数，使它们的和与 <code>target</code> 最接近。</p>
<p>返回这三个数的和。</p>
<p>假定每组输入只存在恰好一个解。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [-1,2,1,-4], target = 1</div>
    <div class="example-output">输出：2</div>
    <div class="example-explain">与 target 最接近的和是 2（-1 + 2 + 1 = 2）。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [0,0,0], target = 1</div>
    <div class="example-output">输出：0</div>
    <div class="example-explain">与 target 最接近的和是 0（0 + 0 + 0 = 0）。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：固定三元组中第一个数的位置（排序后作为最小候选）<br><b>维护</b>：外层枚举，每轮锁定 <code>nums[i]</code> 后在内层找最优的 (l,r)<br><b>更新</b>：<code>for i in range(n-2)</code>，每轮结束后 <code>i++</code></td></tr>
    <tr><td><code>l</code></td><td>int</td><td><b>定义</b>：在 i 右侧区间内指向较小候选值的左指针<br><b>维护</b>：当前三数和偏小则右移，以增大总和<br><b>更新</b>：初始 <code>l=i+1</code>；当 <code>s &lt; target</code> 时 <code>l++</code></td></tr>
    <tr><td><code>r</code></td><td>int</td><td><b>定义</b>：在 i 右侧区间内指向较大候选值的右指针<br><b>维护</b>：当前三数和偏大则左移，以减小总和<br><b>更新</b>：初始 <code>r=n-1</code>；当 <code>s &gt; target</code> 时 <code>r--</code></td></tr>
    <tr><td><code>best</code></td><td>int</td><td><b>定义</b>：截至目前与 <code>target</code> 最接近的三数之和<br><b>维护</b>：每算出一组 <code>s</code>，若 <code>|s-target|</code> 更小则刷新<br><b>更新</b>：初始可用前三项之和；遍历中 <code>if abs(s-target) &lt; abs(best-target): best=s</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先写暴力：三重循环枚举三个不同下标，计算和与 target 的差，取最小——O(n³)，能过但太慢。</p>
<p class="thinking-step">2. 重复在哪里？固定第一个数 <code>nums[i]</code> 后，问题变成「在剩余数组里找两数，使三数之和尽量接近 target」。</p>
<p class="thinking-step">3. 排序后，两数之和可以用双指针：和小了 <code>l++</code>，和大了 <code>r--</code>，每步都在缩小与 target 的差距方向移动。</p>
<p class="thinking-step">4. 与 #15 三数之和不同：本题只要一个最接近的和，不需要收集全部三元组，也<b>不必做 i/l/r 去重</b>（题目保证唯一解）。</p>
<p class="thinking-step">5. 若某次 <code>s == target</code>，已不可能更优，可直接返回 <code>s</code>；否则遍历完所有 i 后返回 <code>best</code>。</p>""",
        "code_steps": """<p class="code-step">1. 对 <code>nums</code> 升序排序</p>
<p class="code-step">2. 初始化 <code>best = nums[0]+nums[1]+nums[2]</code>（或第一个合法三数和）</p>
<p class="code-step">3. 外层 <code>for i in range(n-2)</code>，设 <code>l=i+1, r=n-1</code></p>
<p class="code-step">4. 当 <code>l&lt;r</code>：计算 <code>s=nums[i]+nums[l]+nums[r]</code>，用 <code>|s-target|</code> 更新 <code>best</code></p>
<p class="code-step">5. <code>s==target</code> 直接返回；<code>s&lt;target</code> 则 <code>l++</code>，否则 <code>r--</code></p>
<p class="code-step">6. 全部 i 枚举完毕，返回 <code>best</code></p>""",
        "code_python": """class Solution:
    def threeSumClosest(self, nums: list[int], target: int) -> int:
        nums.sort()
        n = len(nums)
        best = nums[0] + nums[1] + nums[2]

        for i in range(n - 2):
            l, r = i + 1, n - 1
            while l < r:
                s = nums[i] + nums[l] + nums[r]
                if abs(s - target) < abs(best - target):
                    best = s
                if s == target:
                    return s
                elif s < target:
                    l += 1
                else:
                    r -= 1

        return best""",
        "code_cpp": """class Solution {
public:
    int threeSumClosest(vector<int>& nums, int target) {
        sort(nums.begin(), nums.end());
        int n = nums.size();
        int best = nums[0] + nums[1] + nums[2];

        for (int i = 0; i < n - 2; i++) {
            int l = i + 1, r = n - 1;
            while (l < r) {
                int s = nums[i] + nums[l] + nums[r];
                if (abs(s - target) < abs(best - target))
                    best = s;
                if (s == target) return s;
                else if (s < target) l++;
                else r--;
            }
        }
        return best;
    }
};
// 时间 O(n²)，空间 O(1)（不计排序）""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记排序：不排序就无法保证双指针单调移动，可能漏掉最优解。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 照搬三数之和的去重逻辑：本题只返回一个最接近的和，且保证唯一解，<b>不需要</b>跳过重复的 i/l/r。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> <code>s==target</code> 时仍继续循环：已命中最优，应立刻返回，否则浪费时间。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：恰好命中 target</div>
    <code>nums = [1,2,3], target = 6 → 6（1+2+3）</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：全零</div>
    <code>nums = [0,0,0], target = 1 → 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：最小长度 n=3</div>
    <code>nums = [-1,2,1], target = 1 → 2（只有一组三元组）</code>
</div>""",
    },

    "validate-binary-search-tree": {
        "type": "BST验证",
        "difficulty": "中等",
        "frontend_id": "98",
        "title": "验证二叉搜索树",
        "time_complexity": "O(n)",
        "space_complexity": "O(n)（递归栈）",
        "description": """<p>给你一个二叉树的根节点 <code>root</code>，判断其是否是一个<b>有效的二叉搜索树（BST）</b>。</p>
<p>有效 BST 定义如下：</p>
<ul>
<li>节点的左子树只包含<b>严格小于</b>当前节点的值</li>
<li>节点的右子树只包含<b>严格大于</b>当前节点的值</li>
<li>所有左子树和右子树自身必须也是二叉搜索树</li>
</ul>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：root = [2,1,3]</div>
    <div class="example-output">输出：true</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：root = [5,1,4,null,null,3,6]</div>
    <div class="example-output">输出：false</div>
    <div class="example-explain">根节点 5，右子树中节点 4 小于 5，违反 BST 性质。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>low</code></td><td>int / long</td><td><b>定义</b>：当前子树所有节点值的下界（不含）<br><b>维护</b>：进入左子树时不变；进入右子树时更新为 <code>root.val</code><br><b>更新</b>：递归右子树传 <code>low=root.val</code></td></tr>
    <tr><td><code>high</code></td><td>int / long</td><td><b>定义</b>：当前子树所有节点值的上界（不含）<br><b>维护</b>：进入右子树时不变；进入左子树时更新为 <code>root.val</code><br><b>更新</b>：递归左子树传 <code>high=root.val</code></td></tr>
    <tr><td><code>root.val</code></td><td>int</td><td><b>定义</b>：当前节点的值<br><b>维护</b>：必须满足 <code>low &lt; root.val &lt; high</code><br><b>更新</b>：不满足则整棵子树无效，立即返回 false</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想：只比较「当前节点和直接子节点」够不够？不够——比如 [5,1,4,null,null,3,6] 中 3 在 5 的右子树里，但 3 &lt; 5。</p>
<p class="thinking-step">2. 重复在哪里？每个节点不仅要大于左孩子、小于右孩子，还要落在「祖先链」允许的区间内。</p>
<p class="thinking-step">3. 优化：DFS 时携带合法区间 (low, high)，当前值必须在开区间内。</p>
<p class="thinking-step">4. 递归左子树时上界收紧为 root.val；递归右子树时下界收紧为 root.val。</p>
<p class="thinking-step">5. 空节点视为合法；任一子树不合法则整棵树不合法。</p>""",
        "code_steps": """<p class="code-step">1. 定义 <code>dfs(node, low, high)</code>：空节点返回 true</p>
<p class="code-step">2. 若 <code>node.val &lt;= low</code> 或 <code>node.val &gt;= high</code>，返回 false</p>
<p class="code-step">3. 左子树传 <code>(low, node.val)</code>，右子树传 <code>(node.val, high)</code></p>
<p class="code-step">4. 左右子树都合法才返回 true</p>
<p class="code-step">5. 入口调用 <code>dfs(root, -∞, +∞)</code>，注意用 long 避免 INT_MIN/INT_MAX 边界溢出</p>""",
        "code_python": """class Solution:
    def isValidBST(self, root: TreeNode) -> bool:
        def dfs(node, low, high):
            if not node:
                return True
            if not (low < node.val < high):
                return False
            return (
                dfs(node.left, low, node.val)
                and dfs(node.right, node.val, high)
            )

        return dfs(root, float("-inf"), float("inf"))""",
        "code_cpp": """class Solution {
public:
    bool isValidBST(TreeNode* root) {
        return dfs(root, LONG_MIN, LONG_MAX);
    }

    bool dfs(TreeNode* node, long low, long high) {
        if (!node) return true;
        if (node->val <= low || node->val >= high)
            return false;
        return dfs(node->left, low, node->val)
            && dfs(node->right, node->val, high);
    }
};
// 时间 O(n)，空间 O(n)（递归栈）""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 只比较父子节点：右子树里可能出现小于根的值（经典反例 [5,1,4,null,null,3,6]）。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 边界用 <code>&lt;=</code> / <code>&gt;=</code> 判非法：BST 要求<b>严格</b>小于/大于，相等也不合法。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> C++ 用 <code>INT_MIN/INT_MAX</code> 作初始边界时，节点值等于边界会溢出比较；应使用 <code>long</code> 或中序遍历 + <code>prev</code>。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单节点</div>
    <code>root = [1] → true</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：相等值</div>
    <code>root = [2,2,2] → false（左孩子等于根）</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：INT 边界</div>
    <code>root = [2147483647] → true（long 边界不会误判）</code>
</div>""",
    },

    "recover-binary-search-tree": {
        "type": "BST恢复",
        "difficulty": "中等",
        "frontend_id": "99",
        "title": "恢复二叉搜索树",
        "time_complexity": "O(n)",
        "space_complexity": "O(h)（递归栈，h 为树高）",
        "description": """<p>给你二叉搜索树的根节点 <code>root</code>，该树中的 <strong>恰好</strong> 两个节点的值被错误地交换。请在不改变其结构的情况下，恢复这棵树。</p>
<p><code>2 &lt;= 节点数 &lt;= 1000</code>，节点值在 32 位有符号整数范围内。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：root = [1,3,null,null,2]</div>
    <div class="example-output">输出：[3,1,null,null,2]</div>
    <div class="example-explain">3 不能是 1 的左孩子，因为 3 &gt; 1。交换 1 和 3 使二叉搜索树有效。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：root = [3,1,4,null,null,2]</div>
    <div class="example-output">输出：[2,1,4,null,null,3]</div>
    <div class="example-explain">2 不能在 3 的右子树中，因为 2 &lt; 3。交换 2 和 3 使二叉搜索树有效。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>prev</code></td><td>TreeNode*</td><td><b>定义</b>：中序遍历中「刚访问完」的上一节点<br><b>维护</b>：每访问一个节点后，<code>prev</code> 指向该节点，供下一轮比较<br><b>更新</b>：处理完 <code>node</code> 后令 <code>prev = node</code></td></tr>
    <tr><td><code>first</code></td><td>TreeNode*</td><td><b>定义</b>：第一次「逆序对」里较大的那个节点（应被换下去的错值）<br><b>维护</b>：仅在尚未记录时赋值，之后不再改变<br><b>更新</b>：当 <code>prev.val &gt; node.val</code> 且 <code>first</code> 为空时，<code>first = prev</code></td></tr>
    <tr><td><code>second</code></td><td>TreeNode*</td><td><b>定义</b>：当前逆序对里较小的那个节点（应被换上来的错值）<br><b>维护</b>：每发现一次逆序都更新为当前的 <code>node</code>（非相邻交换时会出现两次逆序）<br><b>更新</b>：当 <code>prev.val &gt; node.val</code> 时，<code>second = node</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：收集所有节点值，排序后与当前中序序列比对找两个错位下标，再改值——需要 O(n log n) 且要额外数组，结构明明没变，何必排序？</p>
<p class="thinking-step">2. 重复在哪里？BST 的中序遍历一定是<strong>严格递增</strong>；只交换了两个值，等价于中序数组里恰好有两个位置「破坏了单调性」，形成 1～2 个逆序对 <code>prev &gt; curr</code>。</p>
<p class="thinking-step">3. 一次中序 DFS：维护 <code>prev</code>，若 <code>prev.val &gt; node.val</code>，说明这对相邻中序元素逆序——<code>prev</code> 是较大错值、<code>node</code> 是较小错值。</p>
<p class="thinking-step">4. 两个逆序对（不相邻交换）：第一次逆序定 <code>first</code>，每次逆序都更新 <code>second</code>，最终 <code>second</code> 是第二次逆序的较小者；只有一个逆序（相邻交换）时，<code>first</code> 与 <code>second</code> 就是这一对。</p>
<p class="thinking-step">5. 遍历结束后交换 <code>first.val</code> 与 <code>second.val</code>，不改指针结构，树恢复为合法 BST。</p>""",
        "code_steps": """<p class="code-step">1. 初始化 <code>prev = first = second = None</code></p>
<p class="code-step">2. 定义中序 <code>dfs(node)</code>：空则返回；先 <code>dfs(node.left)</code></p>
<p class="code-step">3. 访问根：若 <code>prev</code> 存在且 <code>prev.val &gt; node.val</code>，则若 <code>first</code> 为空令 <code>first = prev</code>，并令 <code>second = node</code></p>
<p class="code-step">4. <code>prev = node</code>，再 <code>dfs(node.right)</code></p>
<p class="code-step">5. 入口 <code>dfs(root)</code> 后交换 <code>first.val</code> 与 <code>second.val</code></p>""",
        "code_python": """class Solution:
    def recoverTree(self, root: TreeNode) -> None:
        self.prev = self.first = self.second = None

        def dfs(node):
            if not node:
                return
            dfs(node.left)
            if self.prev and self.prev.val > node.val:
                if not self.first:
                    self.first = self.prev
                self.second = node
            self.prev = node
            dfs(node.right)

        dfs(root)
        if self.first and self.second:
            self.first.val, self.second.val = self.second.val, self.first.val""",
        "code_cpp": """class Solution {
    TreeNode* prev = nullptr;
    TreeNode* first = nullptr;
    TreeNode* second = nullptr;

    void dfs(TreeNode* node) {
        if (!node) return;
        dfs(node->left);
        if (prev && prev->val > node->val) {
            if (!first) first = prev;
            second = node;
        }
        prev = node;
        dfs(node->right);
    }

public:
    void recoverTree(TreeNode* root) {
        dfs(root);
        if (first && second)
            swap(first->val, second->val);
    }
};
// 时间 O(n)，空间 O(h)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 相邻两节点交换时只有一次逆序，必须在<strong>每次</strong>逆序时都更新 <code>second</code>，不能只记录第一次。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 比较的是中序<strong>相邻</strong>的 <code>prev</code> 与当前节点，不是父子比较；前序/后序无法直接看出全局有序性。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 误把节点指针交换：题目要求不改变结构，只交换两个节点的 <code>val</code>。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：相邻节点交换</div>
    <code>root = [1,3,null,null,2] → 交换 1 与 3（中序仅一处逆序）</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：非相邻交换</div>
    <code>root = [3,1,4,null,null,2] → first=3, second=2</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：最小树</div>
    <code>仅 2 个节点且值颠倒 → 一次逆序即恢复</code>
</div>""",
    },

    "same-tree": {
        "type": "树后序递归",
        "difficulty": "简单",
        "frontend_id": "100",
        "title": "相同的树",
        "time_complexity": "O(n)",
        "space_complexity": "O(h)（递归栈，h 为树高；BFS 队列同理）",
        "description": """<p>给你两棵二叉树的根节点 <code>p</code> 和 <code>q</code>，编写一个函数来检验这两棵树是否相同。</p>
<p>如果两棵树在<strong>结构上相同</strong>，并且对应节点具有<strong>相同的值</strong>，则认为它们是相同的。</p>
<p>节点数目在 <code>[0, 100]</code>，节点值在 32 位有符号整数范围内。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：p = [1,2,3], q = [1,2,3]</div>
    <div class="example-output">输出：true</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：p = [1,2], q = [1,null,2]</div>
    <div class="example-output">输出：false</div>
    <div class="example-explain">p 的右子树为空，q 的右子树有节点 2，结构不同。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：p = [1,2,1], q = [1,1,2]</div>
    <div class="example-output">输出：false</div>
    <div class="example-explain">左右孩子位置对调，结构不同。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>p</code> / <code>q</code></td><td>TreeNode*</td><td><b>定义</b>：当前正在对齐比较的两棵树的「同步根」<br><b>维护</b>：每次递归/迭代都同时指向结构上一一对应的节点；若一方为空另一方非空则已可判假<br><b>更新</b>：处理完当前层后，<code>p,q</code> 分别移向各自的 <code>left</code>，再移向各自的 <code>right</code></td></tr>
    <tr><td><code>dfs(p,q)</code></td><td>bool</td><td><b>定义</b>：以 <code>p</code>、<code>q</code> 为根的子树是否完全相同<br><b>维护</b>：真当且仅当当前节点值相等且左右子树分别相同；空对空为真<br><b>更新</b>：<code>return dfs(p.left,q.left) and dfs(p.right,q.right)</code>（值不等或一空一非空时短路为假）</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力直觉：把两棵树分别中序/前序序列化再比较字符串——能判值序列，但<strong>结构</strong>信息容易丢（例如示例 2 的 <code>null</code> 位置），还要额外编码空指针，不如直接同步走树。</p>
<p class="thinking-step">2. 重复在哪里？「是否相同」在每一对对齐节点上问的是同一句话：值是否相等、左子树是否相同、右子树是否相同——子问题与整题同型，天然递归。</p>
<p class="thinking-step">3. 同步 DFS：若 <code>p、q</code> 都空 → <code>true</code>；仅一方空 → <code>false</code>；值不等 → <code>false</code>；否则答案 = 左对左 AND 右对右。</p>
<p class="thinking-step">4. 示例 2：<code>p=[1,2]</code> 在根处左孩子都是 2，但 <code>p.right</code> 为空而 <code>q.right</code> 为 2，在右子树对齐时「一空一非空」，直接假。</p>
<p class="thinking-step">5. 每个节点访问常数次，时间 O(n)；递归深度 O(h)，链状树最坏 O(n)。BFS 双队列同步出队是同一逻辑的迭代写法。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>p</code> 与 <code>q</code> 均为空，返回 <code>true</code></p>
<p class="code-step">2. 若仅一方为空，或 <code>p.val != q.val</code>，返回 <code>false</code></p>
<p class="code-step">3. 返回 <code>isSameTree(p.left, q.left) and isSameTree(p.right, q.right)</code></p>
<p class="code-step">4. （迭代备选）双队列同时入队根；循环中成对弹出，判空与值，再把左右孩子成对入队</p>""",
        "code_python": """class Solution:
    def isSameTree(self, p: TreeNode | None, q: TreeNode | None) -> bool:
        if not p and not q:
            return True
        if not p or not q or p.val != q.val:
            return False
        return (
            self.isSameTree(p.left, q.left)
            and self.isSameTree(p.right, q.right)
        )

# 迭代（双队列同步）：
# from collections import deque
# def isSameTree(self, p, q):
#     qp, qq = deque([p]), deque([q])
#     while qp:
#         a, b = qp.popleft(), qq.popleft()
#         if not a and not b: continue
#         if not a or not b or a.val != b.val: return False
#         qp.append(a.left); qq.append(b.left)
#         qp.append(a.right); qq.append(b.right)
#     return True""",
        "code_cpp": """class Solution {
public:
    bool isSameTree(TreeNode* p, TreeNode* q) {
        if (!p && !q) return true;
        if (!p || !q || p->val != q->val) return false;
        return isSameTree(p->left, q->left)
            && isSameTree(p->right, q->right);
    }
};
// 时间 O(n)，空间 O(h)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 只比较值、不比较空指针：必须「双空为真、一空一假为假」，不能只写 <code>p.val == q.val</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 左右子树对错配对：必须是 <code>(p.left, q.left)</code> 与 <code>(p.right, q.right)</code>，不能写成 <code>p.left</code> 对 <code>q.right</code>（示例 3 会误判）。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> BFS 时只用一个队列交替存两棵树：应双队列或队列存 <code>pair</code>，保证每一层节点成对比较。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：两棵都空</div>
    <code>p = null, q = null → true</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：一空一非空</div>
    <code>p = [1], q = [] → false</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：单节点值相同</div>
    <code>p = [1], q = [1] → true</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：结构不同（官方示例 2）</div>
    <code>p = [1,2], q = [1,null,2] → false</code>
</div>""",
    },

    "symmetric-tree": {
        "type": "树后序递归",
        "difficulty": "简单",
        "frontend_id": "101",
        "title": "对称二叉树",
        "time_complexity": "O(n)",
        "space_complexity": "O(h)（递归栈，h 为树高；BFS 队列同理）",
        "description": """<p>给你一个二叉树的根节点 <code>root</code>，检查它是否轴对称。</p>
<p>轴对称指：以根为轴，左子树与右子树互为镜像——对应位置的节点值相等，且子结构也镜像对应。</p>
<p>节点数目在 <code>[1, 1000]</code>，节点值在 <code>[-100, 100]</code> 范围内。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：root = [1,2,2,3,4,4,3]</div>
    <div class="example-output">输出：true</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：root = [1,2,2,null,3,null,3]</div>
    <div class="example-output">输出：false</div>
    <div class="example-explain">左子树的右孩子为 3，右子树的左孩子为 3，但它们不是镜像位置上的对应节点（一侧缺左孩子、另一侧缺右孩子）。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>left</code> / <code>right</code></td><td>TreeNode*</td><td><b>定义</b>：当前正在做「镜像对齐」的一对节点，初始为 <code>root.left</code> 与 <code>root.right</code><br><b>维护</b>：若两者都空则该对子树镜像成立；仅一方空则整棵树不对称；值不等则假<br><b>更新</b>：下一对为 <code>(left.left, right.right)</code> 与 <code>(left.right, right.left)</code>——外对内、内对外</td></tr>
    <tr><td><code>mirror(a,b)</code></td><td>bool</td><td><b>定义</b>：以 <code>a</code>、<code>b</code> 为根的子树是否互为镜像<br><b>维护</b>：真当且仅当当前值相等，且 <code>a</code> 的左与 <code>b</code> 的右镜像、<code>a</code> 的右与 <code>b</code> 的左镜像<br><b>更新</b>：<code>return mirror(a.left,b.right) and mirror(a.right,b.left)</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力直觉：把树按层序列化再判断字符串是否回文——要编码空指针且层序与「镜像」定义不完全一致，实现啰嗦。</p>
<p class="thinking-step">2. 重复在哪里？「是否对称」在根处等价于：左、右子树是否<strong>互为镜像</strong>；而「两子树是否镜像」在每一对对齐节点上又是同一类问题——子问题同型，适合递归。</p>
<p class="thinking-step">3. 与「相同的树」对比：相同树是 <code>(p.left,q.left)</code> 与 <code>(p.right,q.right)</code>；镜像则是 <code>(a.left,b.right)</code> 与 <code>(a.right,b.left)</code>，内外交叉配对。</p>
<p class="thinking-step">4. 示例 2：<code>[1,2,2,null,3,null,3]</code> 在比较 <code>(2,null)</code> 与 <code>(2,3)</code> 时一空一非空，直接假。</p>
<p class="thinking-step">5. 单节点树 <code>[1]</code> 无左右孩子，<code>isSymmetric</code> 在检查 <code>root.left</code> 与 <code>root.right</code> 双空时即真；总时间 O(n)，空间 O(h)。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>root</code> 为空，返回 <code>true</code>（题目 n≥1 时通常可省略）</p>
<p class="code-step">2. 定义 <code>mirror(a,b)</code>：双空 → <code>true</code>；一空一非空或 <code>a.val != b.val</code> → <code>false</code></p>
<p class="code-step">3. 返回 <code>mirror(a.left,b.right) and mirror(a.right,b.left)</code></p>
<p class="code-step">4. <code>isSymmetric(root)</code> 调用 <code>mirror(root.left, root.right)</code></p>
<p class="code-step">5. （迭代备选）队列成对入队 <code>(left,right)</code>，弹出后按镜像规则把孩子成对入队</p>""",
        "code_python": """class Solution:
    def isSymmetric(self, root: TreeNode | None) -> bool:
        def mirror(a: TreeNode | None, b: TreeNode | None) -> bool:
            if not a and not b:
                return True
            if not a or not b or a.val != b.val:
                return False
            return mirror(a.left, b.right) and mirror(a.right, b.left)

        if not root:
            return True
        return mirror(root.left, root.right)

# 迭代（队列存镜像对）：
# from collections import deque
# def isSymmetric(self, root):
#     if not root: return True
#     q = deque([(root.left, root.right)])
#     while q:
#         a, b = q.popleft()
#         if not a and not b: continue
#         if not a or not b or a.val != b.val: return False
#         q.append((a.left, b.right))
#         q.append((a.right, b.left))
#     return True""",
        "code_cpp": """class Solution {
public:
    bool isSymmetric(TreeNode* root) {
        return mirror(root->left, root->right);
    }
    bool mirror(TreeNode* a, TreeNode* b) {
        if (!a && !b) return true;
        if (!a || !b || a->val != b->val) return false;
        return mirror(a->left, b->right) && mirror(a->right, b->left);
    }
};
// 时间 O(n)，空间 O(h)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 误用「相同树」配对：写成 <code>mirror(a.left,b.left)</code> 会把「结构对称」当成「两棵相同子树」，示例 1 仍可能对，但镜像定义错误。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 只比较根左右值相等就返回 <code>true</code>：必须递归检查整棵左右子树是否镜像。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> BFS 入队顺序错：第二对必须是 <code>(a.left,b.right)</code> 与 <code>(a.right,b.left)</code>，不能两对都按同侧孩子入队。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单节点</div>
    <code>root = [1] → true</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：官方示例 1（完全对称）</div>
    <code>root = [1,2,2,3,4,4,3] → true</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：官方示例 2（缺一侧孩子）</div>
    <code>root = [1,2,2,null,3,null,3] → false</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：根左右值不等</div>
    <code>root = [1,2,3] → false</code>
</div>""",
    },

    "binary-tree-level-order-traversal": {
        "type": "树层序BFS",
        "difficulty": "中等",
        "frontend_id": "102",
        "title": "二叉树的层序遍历",
        "time_complexity": "O(n)",
        "space_complexity": "O(n)（队列最坏存满一层，约 n/2 个节点）",
        "description": """<p>给你二叉树的根节点 <code>root</code>，返回其节点值的 <strong>层序遍历</strong>（即逐层地、从左到右访问所有节点）。</p>
<p>节点数目在 <code>[0, 2000]</code> 内，节点值在 <code>[-1000, 1000]</code> 范围内。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：root = [3,9,20,null,null,15,7]</div>
    <div class="example-output">输出：[[3],[9,20],[15,7]]</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：root = [1]</div>
    <div class="example-output">输出：[[1]]</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：root = []</div>
    <div class="example-output">输出：[]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>q</code></td><td>deque&lt;TreeNode*&gt;</td><td><b>定义</b>：待扩展的节点队列，按「先进先出」保证同一层从左到右、由浅入深<br><b>维护</b>：队列中任意时刻的节点，其深度相同或相邻两层（取决于是否在轮内清空）<br><b>更新</b>：每轮弹出当前层全部节点后，把它们的孩子按左→右顺序入队</td></tr>
    <tr><td><code>level</code></td><td>list&lt;int&gt;</td><td><b>定义</b>：当前正在收集的这一层的节点值（从左到右）<br><b>维护</b>：本轮 <code>for _ in range(len(q))</code> 内，每弹出一个节点就追加其 <code>val</code><br><b>更新</b>：一轮结束后 <code>ans.append(level)</code>，再开启下一层</td></tr>
    <tr><td><code>ans</code></td><td>list&lt;list&lt;int&gt;&gt;</td><td><b>定义</b>：最终层序结果，外层下标为层号（0 为根层）<br><b>维护</b>：每处理完一层，<code>ans</code> 多一个内层数组<br><b>更新</b>：<code>ans.append(level)</code>；空树直接返回 <code>[]</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力直觉：先 DFS 记录每个节点的深度，再按深度桶收集——要对每个深度排序同层顺序，还得额外保证「同层从左到右」，实现绕。</p>
<p class="thinking-step">2. 重复在哪里？层序的本质是「先访问离根近的，再访问远的」——这正是 BFS：用队列把「下一批要处理的节点」按发现顺序排好，天然一层一层推进。</p>
<p class="thinking-step">3. 关键技巧：不能弹一个就随便把子节点混进当前层——每轮用 <code>size = len(q)</code> 固定「这一层要处理几个」，处理完再开始下一层，否则深度会糊在一起。</p>
<p class="thinking-step">4. 示例 1：队列先 <code>[3]</code> → 层 <code>[3]</code>；入队 9、20 → 层 <code>[9,20]</code>；再入队 15、7 → 层 <code>[15,7]</code>。</p>
<p class="thinking-step">5. 每个节点入队、出队各一次，时间 O(n)；满二叉树最后一层约 n/2 节点在队列里，空间 O(n)。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>root</code> 为空，返回 <code>[]</code></p>
<p class="code-step">2. 初始化 <code>ans = []</code>，<code>q = deque([root])</code></p>
<p class="code-step">3. 当队列非空：新建 <code>level = []</code>，令 <code>size = len(q)</code></p>
<p class="code-step">4. 循环 <code>size</code> 次：<code>node = q.popleft()</code>，<code>level.append(node.val)</code>；若 <code>node.left</code> / <code>node.right</code> 非空则依次入队</p>
<p class="code-step">5. 将 <code>level</code> 追加到 <code>ans</code>，回到步骤 3</p>
<p class="code-step">6. 返回 <code>ans</code>（DFS+深度哈希表是备选，面试标准写法是上述 BFS）</p>""",
        "code_python": """from collections import deque

class Solution:
    def levelOrder(self, root: TreeNode | None) -> list[list[int]]:
        if not root:
            return []
        ans: list[list[int]] = []
        q: deque[TreeNode] = deque([root])
        while q:
            level: list[int] = []
            for _ in range(len(q)):
                node = q.popleft()
                level.append(node.val)
                if node.left:
                    q.append(node.left)
                if node.right:
                    q.append(node.right)
            ans.append(level)
        return ans""",
        "code_cpp": """class Solution {
public:
    vector<vector<int>> levelOrder(TreeNode* root) {
        vector<vector<int>> ans;
        if (!root) return ans;
        queue<TreeNode*> q;
        q.push(root);
        while (!q.empty()) {
            int size = (int)q.size();
            vector<int> level;
            for (int i = 0; i < size; ++i) {
                TreeNode* node = q.front();
                q.pop();
                level.push_back(node->val);
                if (node->left) q.push(node->left);
                if (node->right) q.push(node->right);
            }
            ans.push_back(std::move(level));
        }
        return ans;
    }
};
// 时间 O(n)，空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 不用 <code>size = len(q)</code> 而写成 <code>while (!q.empty())</code> 只弹一个：会把下一层节点混进当前 <code>level</code>，输出变成一维或层界错乱。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 孩子入队顺序写反（先右后左）：同层仍完整，但「从左到右」题意要求先左后右。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 空树未特判：对 <code>nullptr</code> 仍入队会导致空指针访问；应直接返回 <code>[]</code>。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空树</div>
    <code>root = [] → []</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单节点</div>
    <code>root = [1] → [[1]]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：官方示例 1</div>
    <code>root = [3,9,20,null,null,15,7] → [[3],[9,20],[15,7]]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：只有左孩子（链）</div>
    <code>root = [1,2,null,3] → [[1],[2],[3]]</code>（每层一个节点）
</div>""",
    },

    "binary-tree-level-order-traversal-ii": {
        "type": "树层序BFS",
        "difficulty": "中等",
        "frontend_id": "107",
        "title": "二叉树的层序遍历 II",
        "time_complexity": "O(n)",
        "space_complexity": "O(n)（队列最坏存满一层，约 n/2 个节点）",
        "description": """<p>给你二叉树的根节点 <code>root</code>，返回其节点值的 <strong>自底向上的层序遍历</strong>（即按从叶子节点所在层到根节点所在的层，逐层从左向右遍历）。</p>
<p>节点数目在 <code>[0, 2000]</code> 内，节点值在 <code>[-1000, 1000]</code> 范围内。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：root = [3,9,20,null,null,15,7]</div>
    <div class="example-output">输出：[[15,7],[9,20],[3]]</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：root = [1]</div>
    <div class="example-output">输出：[[1]]</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：root = []</div>
    <div class="example-output">输出：[]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>q</code></td><td>deque&lt;TreeNode*&gt;</td><td><b>定义</b>：BFS 队列，与 #102 相同，按层从左到右扩展<br><b>维护</b>：每轮处理固定 <code>size</code> 个节点，保证一层一层推进<br><b>更新</b>：弹出节点后将其非空孩子按左→右入队</td></tr>
    <tr><td><code>level</code></td><td>list&lt;int&gt;</td><td><b>定义</b>：当前层从左到右的节点值<br><b>维护</b>：本轮内每弹出一个节点追加 <code>val</code><br><b>更新</b>：一层收集完后写入结果（见 <code>ans</code>）</td></tr>
    <tr><td><code>ans</code></td><td>list&lt;list&lt;int&gt;&gt;</td><td><b>定义</b>：自底向上的层序结果，<code>ans[0]</code> 为最底层<br><b>维护</b>：可先按顶向下 BFS 收集再整体 <code>reverse</code>，或每层 <code>insert(0, level)</code> / <code>appendleft</code><br><b>更新</b>：每完成一层即按题意顺序并入；空树返回 <code>[]</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力直觉：和 #102 一样 BFS 得到 <code>[[3],[9,20],[15,7]]</code>，最后把整个外层列表反转——思路直接，代码也最短。</p>
<p class="thinking-step">2. 重复在哪里？层内收集逻辑与 #102 完全相同，唯一差别是输出顺序：根层应在最后，叶子层应在最前。</p>
<p class="thinking-step">3. 两种等价写法：① BFS 正常 <code>append</code> 每层，结束 <code>ans.reverse()</code>；② 每收集完一层就 <code>ans.insert(0, level)</code> 或双端队列 <code>appendleft</code>，省一次反转但单层插入头是 O(层数)，总仍 O(n²) 最坏——面试推荐先 BFS 再反转，整体 O(n) 且清晰。</p>
<p class="thinking-step">4. 示例 1：BFS 得顶向下 <code>[[3],[9,20],[15,7]]</code>，反转后 <code>[[15,7],[9,20],[3]]</code>。</p>
<p class="thinking-step">5. 每个节点仍只入队出队一次，时间 O(n)；空间 O(n)。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>root</code> 为空，返回 <code>[]</code></p>
<p class="code-step">2. 用与 #102 相同的 BFS：队列、每层 <code>size = len(q)</code>、收集 <code>level</code> 并 <code>ans.append(level)</code></p>
<p class="code-step">3. BFS 结束后执行 <code>ans.reverse()</code>（或循环里每层 <code>ans.insert(0, level)</code>）</p>
<p class="code-step">4. 返回 <code>ans</code></p>""",
        "code_python": """from collections import deque

class Solution:
    def levelOrderBottom(self, root: TreeNode | None) -> list[list[int]]:
        if not root:
            return []
        ans: list[list[int]] = []
        q: deque[TreeNode] = deque([root])
        while q:
            level: list[int] = []
            for _ in range(len(q)):
                node = q.popleft()
                level.append(node.val)
                if node.left:
                    q.append(node.left)
                if node.right:
                    q.append(node.right)
            ans.append(level)
        ans.reverse()
        return ans""",
        "code_cpp": """class Solution {
public:
    vector<vector<int>> levelOrderBottom(TreeNode* root) {
        vector<vector<int>> ans;
        if (!root) return ans;
        queue<TreeNode*> q;
        q.push(root);
        while (!q.empty()) {
            int size = (int)q.size();
            vector<int> level;
            for (int i = 0; i < size; ++i) {
                TreeNode* node = q.front();
                q.pop();
                level.push_back(node->val);
                if (node->left) q.push(node->left);
                if (node->right) q.push(node->right);
            }
            ans.push_back(std::move(level));
        }
        reverse(ans.begin(), ans.end());
        return ans;
    }
};
// 时间 O(n)，空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记反转：直接返回 #102 的结果，根层在前，与题意相反。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 在 BFS 内每层 <code>reverse(level)</code>：题意只要求「层与层」自底向上，层内仍从左到右，不要颠倒同层顺序。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 与 #102 相同：不用固定 <code>size</code> 会导致层界混乱；空树须返回 <code>[]</code>。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空树</div>
    <code>root = [] → []</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单节点</div>
    <code>root = [1] → [[1]]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：官方示例 1</div>
    <code>root = [3,9,20,null,null,15,7] → [[15,7],[9,20],[3]]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：只有左孩子（链）</div>
    <code>root = [1,2,null,3] → [[3],[2],[1]]</code>
</div>""",
    },

    "binary-tree-zigzag-level-order-traversal": {
        "type": "树层序BFS",
        "difficulty": "中等",
        "frontend_id": "103",
        "title": "二叉树的锯齿形层序遍历",
        "time_complexity": "O(n)",
        "space_complexity": "O(n)（队列最坏存满一层，约 n/2 个节点）",
        "description": """<p>给你二叉树的根节点 <code>root</code>，返回其节点值的 <strong>锯齿形层序遍历</strong>（先从左往右，再从右往左，层与层之间交替进行）。</p>
<p>节点数目在 <code>[0, 2000]</code> 内，节点值在 <code>[-100, 100]</code> 范围内。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：root = [3,9,20,null,null,15,7]</div>
    <div class="example-output">输出：[[3],[20,9],[15,7]]</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：root = [1]</div>
    <div class="example-output">输出：[[1]]</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：root = []</div>
    <div class="example-output">输出：[]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>q</code></td><td>deque&lt;TreeNode*&gt;</td><td><b>定义</b>：BFS 队列，与 #102 相同，孩子始终按左→右入队以保证「同层从左到右被发现」<br><b>维护</b>：每轮处理固定 <code>size</code> 个节点，对应当前层<br><b>更新</b>：弹出节点后将其非空子节点依次入队</td></tr>
    <tr><td><code>level</code></td><td>list&lt;int&gt;</td><td><b>定义</b>：当前层按 BFS 顺序收集到的节点值（总是从左到右）<br><b>维护</b>：一轮 <code>size</code> 次弹出内依次 <code>append(node.val)</code><br><b>更新</b>：写入 <code>ans</code> 前若当前层需「从右往左」展示，则对 <code>level</code> 做 <code>reverse</code></td></tr>
    <tr><td><code>left_to_right</code></td><td>bool</td><td><b>定义</b>：本层写入答案时是否保持左→右（根层为 <code>true</code>）<br><b>维护</b>：奇数层（0-based 的 1、3、5…）为 <code>false</code>，需反转 <code>level</code><br><b>更新</b>：每处理完一层执行 <code>left_to_right = not left_to_right</code></td></tr>
    <tr><td><code>ans</code></td><td>list&lt;list&lt;int&gt;&gt;</td><td><b>定义</b>：锯齿形层序结果，外层为层号<br><b>维护</b>：每层一个内层数组，方向由 <code>left_to_right</code> 决定<br><b>更新</b>：<code>ans.append(level)</code> 或 <code>ans.append(level[::-1])</code> 的等价写法</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力直觉：先按 #102 做普通层序得到 <code>[[3],[9,20],[15,7]]</code>，再对第 1、3、5… 层（0-based 下标为奇数）反转内层数组——正确且好写，多一次 O(宽度) 反转，总仍 O(n)。</p>
<p class="thinking-step">2. 重复在哪里？锯齿形与普通层序的 BFS 骨架完全一样：队列、按层 <code>size</code> 分批、孩子左→右入队；唯一差别是「这一层写入答案的顺序」。</p>
<p class="thinking-step">3. 关键技巧：不要在入队时交替「先右后左」——那样会破坏下一层 BFS 的发现顺序；应在收集完本层 <code>level</code> 后，根据层号决定是否 <code>reverse</code>，或双端队列按方向头/尾插入（等价思路）。</p>
<p class="thinking-step">4. 示例 1：层 0 <code>[3]</code> 不变；层 1 收集 <code>[9,20]</code> 反转为 <code>[20,9]</code>；层 2 <code>[15,7]</code> 不变 → <code>[[3],[20,9],[15,7]]</code>。</p>
<p class="thinking-step">5. 每个节点仍只入队出队一次，时间 O(n)；空间 O(n)。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>root</code> 为空，返回 <code>[]</code></p>
<p class="code-step">2. <code>ans = []</code>，<code>q = deque([root])</code>，<code>left_to_right = True</code></p>
<p class="code-step">3. 当队列非空：新建 <code>level = []</code>，<code>size = len(q)</code></p>
<p class="code-step">4. 循环 <code>size</code> 次弹出节点，收集 <code>val</code>，非空子节点按左→右入队</p>
<p class="code-step">5. 若 <code>not left_to_right</code>，<code>level.reverse()</code>；<code>ans.append(level)</code>；<code>left_to_right = not left_to_right</code></p>
<p class="code-step">6. 返回 <code>ans</code></p>""",
        "code_python": """from collections import deque

class Solution:
    def zigzagLevelOrder(self, root: TreeNode | None) -> list[list[int]]:
        if not root:
            return []
        ans: list[list[int]] = []
        q: deque[TreeNode] = deque([root])
        left_to_right = True
        while q:
            level: list[int] = []
            for _ in range(len(q)):
                node = q.popleft()
                level.append(node.val)
                if node.left:
                    q.append(node.left)
                if node.right:
                    q.append(node.right)
            if not left_to_right:
                level.reverse()
            ans.append(level)
            left_to_right = not left_to_right
        return ans""",
        "code_cpp": """class Solution {
public:
    vector<vector<int>> zigzagLevelOrder(TreeNode* root) {
        vector<vector<int>> ans;
        if (!root) return ans;
        queue<TreeNode*> q;
        q.push(root);
        bool leftToRight = true;
        while (!q.empty()) {
            int size = (int)q.size();
            vector<int> level;
            for (int i = 0; i < size; ++i) {
                TreeNode* node = q.front();
                q.pop();
                level.push_back(node->val);
                if (node->left) q.push(node->left);
                if (node->right) q.push(node->right);
            }
            if (!leftToRight) reverse(level.begin(), level.end());
            ans.push_back(std::move(level));
            leftToRight = !leftToRight;
        }
        return ans;
    }
};
// 时间 O(n)，空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 在奇数层把子节点「先右后左」入队：当前层可能看似对了，但下一层 BFS 顺序已乱，锯齿形会全错。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 层号从 1 还是从 0 数错：题意根层从左到右，应对 0-based 的<b>偶数层</b>不反转、奇数层反转（或用 <code>left_to_right</code> 初值 <code>true</code> 每层翻转）。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记按层 <code>size</code> 分批：与 #102 相同，会把多层混在一行里。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空树</div>
    <code>root = [] → []</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单节点</div>
    <code>root = [1] → [[1]]</code>（仅一层，无需反转）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：官方示例 1</div>
    <code>root = [3,9,20,null,null,15,7] → [[3],[20,9],[15,7]]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：两层满二叉</div>
    <code>root = [1,2,3] → [[1],[3,2]]</code>（第二层从右到左）
</div>""",
    },

    "maximum-depth-of-binary-tree": {
        "type": "树后序递归",
        "difficulty": "简单",
        "frontend_id": "104",
        "title": "二叉树的最大深度",
        "time_complexity": "O(n)",
        "space_complexity": "O(h)（递归栈，h 为树高；BFS 队列最坏 O(n)）",
        "description": """<p>给定一个二叉树 <code>root</code>，返回其<strong>最大深度</strong>。</p>
<p>二叉树的最大深度是指从根节点到最远<strong>叶子</strong>节点的最长路径上的<strong>节点数</strong>（边数 + 1）。</p>
<p>树中节点数目在 <code>[0, 10<sup>4</sup>]</code> 内，节点值在 <code>[-100, 100]</code> 范围内。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：root = [3,9,20,null,null,15,7]</div>
    <div class="example-output">输出：3</div>
    <div class="example-explain">最长路径 3 → 20 → 15（或 7），共 3 个节点。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：root = [1,null,2]</div>
    <div class="example-output">输出：2</div>
    <div class="example-explain">只有根到右孩子的链，深度为 2。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：root = []</div>
    <div class="example-output">输出：0</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>root</code></td><td>TreeNode*</td><td><b>定义</b>：当前子树的根，整题从全局根开始向下递归<br><b>维护</b>：每次调用只关心「以 root 为根的子树有多深」<br><b>更新</b>：处理完当前节点后，<code>root</code> 在调用栈中变为父节点传下来的左/右孩子</td></tr>
    <tr><td><code>maxDepth(root)</code></td><td>int</td><td><b>定义</b>：子树 <code>root</code> 的最大深度；空树深度为 0<br><b>维护</b>：真值 = 1 + max(左子树深度, 右子树深度)；叶子左右皆空时子树深度为 1<br><b>更新</b>：<code>return 1 + max(dfs(left), dfs(right))</code>，基线 <code>if (!root) return 0</code></td></tr>
    <tr><td><code>depth</code>（BFS）</td><td>int</td><td><b>定义</b>：层序遍历时当前已完成的层数（根在第 1 层）<br><b>维护</b>：每轮按 <code>size</code> 清空一层队列后 <code>depth += 1</code><br><b>更新</b>：队列为空时 <code>depth</code> 即为答案</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力直觉：从根出发枚举所有根到叶子的路径，记录路径上节点个数取最大——正确但会重复遍历共享前缀，时间可退化到 O(n²)。</p>
<p class="thinking-step">2. 重复在哪里？「整棵树的最大深度」只依赖「左子树有多深、右子树有多深」——子问题与整题同型，且每个节点只需汇总一次左右结果。</p>
<p class="thinking-step">3. 后序递归：空节点返回 0；非空节点深度 = 1 + max(左, 右)。示例 1：左子树 9 为叶子深度 1，右子树 20 下最深 15/7 深度 2，根得 1+max(1,2)=3。</p>
<p class="thinking-step">4. BFS 等价视角：按层扩展队列，每处理完一层 <code>depth++</code>，最后 <code>depth</code> 即最大深度（与 DFS 同 O(n)）。</p>
<p class="thinking-step">5. 每个节点访问常数次，时间 O(n)；递归栈深度 O(h)，链状树最坏 O(n)。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>root</code> 为空，返回 <code>0</code></p>
<p class="code-step">2. 递归求 <code>left = maxDepth(root.left)</code>，<code>right = maxDepth(root.right)</code></p>
<p class="code-step">3. 返回 <code>1 + max(left, right)</code></p>
<p class="code-step">4. （BFS 备选）队列入根，<code>depth = 0</code>；非空则按层 <code>size</code> 弹出、孩子入队，每层结束 <code>depth += 1</code></p>""",
        "code_python": """class Solution:
    def maxDepth(self, root: TreeNode | None) -> int:
        if not root:
            return 0
        return 1 + max(
            self.maxDepth(root.left),
            self.maxDepth(root.right),
        )

# BFS 层数写法：
# from collections import deque
# def maxDepth(self, root):
#     if not root: return 0
#     q = deque([root]); depth = 0
#     while q:
#         for _ in range(len(q)):
#             node = q.popleft()
#             if node.left: q.append(node.left)
#             if node.right: q.append(node.right)
#         depth += 1
#     return depth""",
        "code_cpp": """class Solution {
public:
    int maxDepth(TreeNode* root) {
        if (!root) return 0;
        return 1 + std::max(maxDepth(root->left), maxDepth(root->right));
    }
};
// 时间 O(n)，空间 O(h)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 空树返回 1：题目规定空树深度为 0，基线必须是 <code>if (!root) return 0</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 把「深度」当成边数：题意是节点个数，叶子一层要 +1，不能写成 <code>max(left, right)</code> 而不加当前层。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 与 #111「最小深度」混淆：最小深度要到叶子；最大深度只需看更深的一侧，空子树在 max 里贡献 0 即可。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空树</div>
    <code>root = [] → 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单节点</div>
    <code>root = [1] → 1</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：官方示例 2（右倾链）</div>
    <code>root = [1,null,2] → 2</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：官方示例 1</div>
    <code>root = [3,9,20,null,null,15,7] → 3</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：完全不平衡（链）</div>
    <code>n 个节点一条链 → 深度 n</code>（验证栈深度与返回值）
</div>""",
    },

    "construct-binary-tree-from-preorder-and-inorder-traversal": {
        "type": "树分治",
        "difficulty": "中等",
        "frontend_id": "105",
        "title": "从前序与中序遍历序列构造二叉树",
        "time_complexity": "O(n)",
        "space_complexity": "O(n)（中序下标哈希表 + 递归栈 O(h)）",
        "description": """<p>给定两个整数数组 <code>preorder</code> 和 <code>inorder</code>，其中 <code>preorder</code> 是二叉树的<strong>先序遍历</strong>，<code>inorder</code> 是同一棵树的<strong>中序遍历</strong>，请构造二叉树并返回其根节点。</p>
<p>题目保证 <code>preorder</code> 与 <code>inorder</code> 元素<strong>无重复</strong>，且确实对应一棵二叉树的前序与中序序列；长度相等且在 <code>[1, 3000]</code> 内。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：preorder = [3,9,20,15,7], inorder = [9,3,15,20,7]</div>
    <div class="example-output">输出：[3,9,20,null,null,15,7]</div>
    <div class="example-explain">先序首元素 3 为根；中序里 3 左侧 [9] 为左子树、右侧 [15,20,7] 为右子树，再递归构造。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：preorder = [-1], inorder = [-1]</div>
    <div class="example-output">输出：[-1]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>preorder[pre_i]</code></td><td>int / 游标</td><td><b>定义</b>：全局先序指针，下一个要「落地」为树节点的值<br><b>维护</b>：每创建一个节点后 <code>pre_i += 1</code>，顺序与先序遍历一致<br><b>更新</b>：递归先建左再建右，指针自然扫完整棵树的先序</td></tr>
    <tr><td><code>in_left, in_right</code></td><td>int</td><td><b>定义</b>：当前子树在 <code>inorder</code> 中的闭区间下标<br><b>维护</b>：<code>in_left &gt; in_right</code> 表示空子树，返回 <code>null</code><br><b>更新</b>：根在中序位置 <code>mid</code> 处，左子树 <code>[in_left, mid-1]</code>，右子树 <code>[mid+1, in_right]</code></td></tr>
    <tr><td><code>idx_map[val]</code></td><td>哈希表</td><td><b>定义</b>：中序每个值 → 下标，O(1) 找根在中序中的位置<br><b>维护</b>：构造前一次性建好，全程不变<br><b>更新</b>：读到根值 <code>root_val</code> 后 <code>mid = idx_map[root_val]</code> 用于切分左右区间</td></tr>
    <tr><td><code>root</code></td><td>TreeNode*</td><td><b>定义</b>：当前子树的根，值来自当前 <code>preorder[pre_i]</code><br><b>维护</b>：先挂好 <code>left</code>、<code>right</code> 再返回给上层<br><b>更新</b>：<code>root.left = dfs(...)</code> 再 <code>root.right = dfs(...)</code>（顺序必须与先序一致）</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力直觉：枚举所有二叉树形状，对每个树检查先序、中序是否匹配——指数级，不可行。</p>
<p class="thinking-step">2. 先序的第一个数一定是当前子树的根；中序里根左边的连续段是左子树的中序，右边是右子树的中序——子问题与整题同型，天然分治。</p>
<p class="thinking-step">3. 若每次在中序里线性找根位置并切片 <code>preorder</code>/<code>inorder</code>，最坏 O(n²)；用哈希表记下每个值在中序的下标，配合全局 <code>pre_i</code> 按先序依次「消费」节点，每个值只处理一次 → O(n)。</p>
<p class="thinking-step">4. 示例 1：根 3，中序 mid=1，左区间 [0,0] 得到节点 9，右区间 [2,4] 先建 20 再 15、7，与先序 [20,15,7] 一致。</p>
<p class="thinking-step">5. 递归深度 O(h)，表 O(n)；必须先递归左子树再右子树，否则 <code>pre_i</code> 与先序不对齐。</p>""",
        "code_steps": """<p class="code-step">1. 建 <code>idx_map</code>：<code>inorder[i] → i</code></p>
<p class="code-step">2. 定义 <code>dfs(in_left, in_right)</code>：若 <code>in_left &gt; in_right</code> 返回 <code>null</code></p>
<p class="code-step">3. 取 <code>root_val = preorder[pre_i++]</code>，<code>mid = idx_map[root_val]</code>，新建根节点</p>
<p class="code-step">4. <code>root.left = dfs(in_left, mid - 1)</code>，再 <code>root.right = dfs(mid + 1, in_right)</code></p>
<p class="code-step">5. 从 <code>dfs(0, len(inorder)-1)</code> 返回整棵树的根</p>""",
        "code_python": """class Solution:
    def buildTree(self, preorder: list[int], inorder: list[int]) -> TreeNode | None:
        idx_map = {v: i for i, v in enumerate(inorder)}
        pre_i = 0

        def dfs(in_left: int, in_right: int) -> TreeNode | None:
            nonlocal pre_i
            if in_left > in_right:
                return None
            root_val = preorder[pre_i]
            pre_i += 1
            mid = idx_map[root_val]
            node = TreeNode(root_val)
            node.left = dfs(in_left, mid - 1)
            node.right = dfs(mid + 1, in_right)
            return node

        return dfs(0, len(inorder) - 1)""",
        "code_cpp": """class Solution {
    int pre_i = 0;
    unordered_map<int, int> idx_map;

    TreeNode* dfs(int in_left, int in_right, vector<int>& preorder) {
        if (in_left > in_right) return nullptr;
        int root_val = preorder[pre_i++];
        int mid = idx_map[root_val];
        auto* root = new TreeNode(root_val);
        root->left = dfs(in_left, mid - 1, preorder);
        root->right = dfs(mid + 1, in_right, preorder);
        return root;
    }

public:
    TreeNode* buildTree(vector<int>& preorder, vector<int>& inorder) {
        pre_i = 0;
        idx_map.clear();
        for (int i = 0; i < (int)inorder.size(); ++i)
            idx_map[inorder[i]] = i;
        return dfs(0, (int)inorder.size() - 1, preorder);
    }
};
// 时间 O(n)，空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 先递归右子树再左子树：<code>pre_i</code> 按先序推进，顺序错了会挂错节点。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 右子树中序区间写成 <code>[mid, in_right]</code>：根已在 mid，右子树必须从 <code>mid + 1</code> 开始。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 用切片复制子数组：正确但 Python 切片会多 O(n²) 拷贝；应像上面用下标区间 + 全局先序指针。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单节点</div>
    <code>preorder = [-1], inorder = [-1] → 根 -1，无孩子</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：只有左链</div>
    <code>pre = [1,2,3], in = [3,2,1] → 1 的左子树为空、右子树为 2→3</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：只有右链</div>
    <code>pre = [1,2,3], in = [1,2,3] → 每层只有右孩子</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：官方示例 1</div>
    <code>preorder = [3,9,20,15,7], inorder = [9,3,15,20,7]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：左子树为空区间</div>
    <code>根在中序最左端 → dfs(in_left, mid-1) 立即返回 null</code>
</div>""",
    },

    "construct-binary-tree-from-inorder-and-postorder-traversal": {
        "type": "树分治",
        "difficulty": "中等",
        "frontend_id": "106",
        "title": "从中序与后序遍历序列构造二叉树",
        "time_complexity": "O(n)",
        "space_complexity": "O(n)（中序下标哈希表 + 递归栈 O(h)）",
        "description": """<p>给定两个整数数组 <code>inorder</code> 和 <code>postorder</code>，其中 <code>inorder</code> 是二叉树的<strong>中序遍历</strong>，<code>postorder</code> 是同一棵树的<strong>后序遍历</strong>，请构造二叉树并返回其根节点。</p>
<p>题目保证两数组长度相等、元素<strong>无重复</strong>，且确实对应一棵二叉树的中序与后序序列；长度在 <code>[1, 3000]</code> 内。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：inorder = [9,3,15,20,7], postorder = [9,15,7,20,3]</div>
    <div class="example-output">输出：[3,9,20,null,null,15,7]</div>
    <div class="example-explain">后序末元素 3 为根；中序里 3 左侧 [9] 为左子树、右侧 [15,20,7] 为右子树；从后序右端向左「消费」节点时须<strong>先建右子树再左子树</strong>。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：inorder = [-1], postorder = [-1]</div>
    <div class="example-output">输出：[-1]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>postorder[post_i]</code></td><td>int / 游标</td><td><b>定义</b>：全局后序指针，从数组末尾向前，下一个要「落地」为树节点的值（当前子树的根）<br><b>维护</b>：每创建一个节点后 <code>post_i -= 1</code>，顺序与后序从右向左扫一致<br><b>更新</b>：递归须<strong>先右后左</strong>，才能与后序中「左子树段 → 右子树段 → 根」的布局对齐</td></tr>
    <tr><td><code>in_left, in_right</code></td><td>int</td><td><b>定义</b>：当前子树在 <code>inorder</code> 中的闭区间下标<br><b>维护</b>：<code>in_left &gt; in_right</code> 表示空子树，返回 <code>null</code><br><b>更新</b>：根在中序位置 <code>mid</code> 处，左子树 <code>[in_left, mid-1]</code>，右子树 <code>[mid+1, in_right]</code></td></tr>
    <tr><td><code>idx_map[val]</code></td><td>哈希表</td><td><b>定义</b>：中序每个值 → 下标，O(1) 找根在中序中的位置<br><b>维护</b>：构造前一次性建好，全程不变<br><b>更新</b>：读到根值 <code>root_val</code> 后 <code>mid = idx_map[root_val]</code> 用于切分左右区间</td></tr>
    <tr><td><code>root</code></td><td>TreeNode*</td><td><b>定义</b>：当前子树的根，值来自当前 <code>postorder[post_i]</code><br><b>维护</b>：先挂好 <code>right</code>、<code>left</code> 再返回给上层（与先序题「先左后右」相反）<br><b>更新</b>：<code>root.right = dfs(...)</code> 再 <code>root.left = dfs(...)</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力直觉：枚举所有二叉树形状再验证中序、后序是否匹配——指数级，不可行。</p>
<p class="thinking-step">2. 后序的<strong>最后一个</strong>数一定是当前子树的根；中序里根左边是左子树的中序、右边是右子树的中序——子问题同型，可分治。</p>
<p class="thinking-step">3. 与 #105 先序版对比：先序从前往后取根，递归「先左后右」；后序从后往前取根，后序数组里同一子树的节点是「左段 + 右段 + 根」，从右端消费时必须先处理右子树再左子树，否则 <code>post_i</code> 错位。</p>
<p class="thinking-step">4. 用 <code>idx_map</code> O(1) 找根在中序的位置，配合全局 <code>post_i</code>，每个节点只建一次 → O(n)。</p>
<p class="thinking-step">5. 示例 1：根 3（post 末），中序 mid=1；先建右子树 inorder[15,20,7]，根 20，再 7、15；再建左子树 9。</p>""",
        "code_steps": """<p class="code-step">1. 建 <code>idx_map</code>：<code>inorder[i] → i</code></p>
<p class="code-step">2. <code>post_i = len(postorder) - 1</code>，定义 <code>dfs(in_left, in_right)</code>：若 <code>in_left &gt; in_right</code> 返回 <code>null</code></p>
<p class="code-step">3. 取 <code>root_val = postorder[post_i]</code>，<code>post_i -= 1</code>，<code>mid = idx_map[root_val]</code>，新建根节点</p>
<p class="code-step">4. <strong>先</strong> <code>root.right = dfs(mid + 1, in_right)</code>，<strong>再</strong> <code>root.left = dfs(in_left, mid - 1)</code></p>
<p class="code-step">5. 从 <code>dfs(0, len(inorder)-1)</code> 返回整棵树的根</p>""",
        "code_python": """class Solution:
    def buildTree(self, inorder: list[int], postorder: list[int]) -> TreeNode | None:
        idx_map = {v: i for i, v in enumerate(inorder)}
        post_i = len(postorder) - 1

        def dfs(in_left: int, in_right: int) -> TreeNode | None:
            nonlocal post_i
            if in_left > in_right:
                return None
            root_val = postorder[post_i]
            post_i -= 1
            mid = idx_map[root_val]
            node = TreeNode(root_val)
            node.right = dfs(mid + 1, in_right)
            node.left = dfs(in_left, mid - 1)
            return node

        return dfs(0, len(inorder) - 1)""",
        "code_cpp": """class Solution {
    int post_i = 0;
    unordered_map<int, int> idx_map;

    TreeNode* dfs(int in_left, int in_right, vector<int>& postorder) {
        if (in_left > in_right) return nullptr;
        int root_val = postorder[post_i--];
        int mid = idx_map[root_val];
        auto* root = new TreeNode(root_val);
        root->right = dfs(mid + 1, in_right, postorder);
        root->left = dfs(in_left, mid - 1, postorder);
        return root;
    }

public:
    TreeNode* buildTree(vector<int>& inorder, vector<int>& postorder) {
        idx_map.clear();
        for (int i = 0; i < (int)inorder.size(); ++i)
            idx_map[inorder[i]] = i;
        post_i = (int)postorder.size() - 1;
        return dfs(0, (int)inorder.size() - 1, postorder);
    }
};
// 时间 O(n)，空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 照搬先序题「先左后右」：后序从尾向前消费，必须<strong>先右后左</strong>，否则 <code>post_i</code> 与子树区间不对应。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 根取 <code>postorder[0]</code>：后序根在区间<strong>末尾</strong>，不是开头。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 右子树中序区间写成 <code>[mid, in_right]</code>：根已在 mid，右子树必须从 <code>mid + 1</code> 开始。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单节点</div>
    <code>inorder = [-1], postorder = [-1] → 根 -1，无孩子</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：只有左链</div>
    <code>in = [3,2,1], post = [3,2,1] → 每层只有左孩子，后序与左链逆序一致</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：只有右链</div>
    <code>in = [1,2,3], post = [1,2,3] → 每层只有右孩子</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：官方示例 1</div>
    <code>inorder = [9,3,15,20,7], postorder = [9,15,7,20,3]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：右子树为空</div>
    <code>根在中序最右端 → dfs(mid+1, in_right) 立即返回 null，再建左子树</code>
</div>""",
    },

    "convert-sorted-array-to-binary-search-tree": {
        "type": "树分治",
        "difficulty": "简单",
        "frontend_id": "108",
        "title": "将有序数组转换为二叉搜索树",
        "time_complexity": "O(n)",
        "space_complexity": "O(n)（递归栈 O(log n)～O(n)，共建 n 个节点）",
        "description": """<p>给你一个整数数组 <code>nums</code>，其中元素已经按<strong>升序</strong>排列，请你将其转换为一棵<strong>高度平衡</strong>的二叉搜索树。</p>
<p>高度平衡二叉树是指：每个节点的左右两个子树的高度差不超过 1。数组长度在 <code>[1, 10<sup>4</sup>]</code> 内，元素严格递增。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [-10,-3,0,5,9]</div>
    <div class="example-output">输出：[0,-3,9,-10,null,5]</div>
    <div class="example-explain">取中点 0 为根；左段 [-10,-3] 根 -3、左子 -10；右段 [5,9] 根 9、左子 5。另一合法答案如 [0,-10,5,null,-3,null,9]。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [1,3]</div>
    <div class="example-output">输出：[3,1] 或 [1,null,3]（均为高度平衡 BST）</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>left, right</code></td><td>int</td><td><b>定义</b>：当前子树在有序数组 <code>nums</code> 上的闭区间下标<br><b>维护</b>：<code>left &gt; right</code> 表示空子树，返回 <code>null</code><br><b>更新</b>：根落在 <code>mid</code> 后，左子树 <code>[left, mid-1]</code>、右子树 <code>[mid+1, right]</code></td></tr>
    <tr><td><code>mid</code></td><td>int</td><td><b>定义</b>：当前区间的「中点」下标，其值作为子树根节点<br><b>维护</b>：有序数组的中序遍历即自身，<code>nums[mid]</code> 满足 BST 中序性质<br><b>更新</b>：常用 <code>mid = (left + right) // 2</code>（或偏左/偏右中点，多种答案均合法）</td></tr>
    <tr><td><code>root</code></td><td>TreeNode*</td><td><b>定义</b>：当前区间对应的 BST 根，值为 <code>nums[mid]</code><br><b>维护</b>：先建根，再递归挂左、右子树（顺序任意）<br><b>更新</b>：<code>root.left = dfs(left, mid-1)</code>，<code>root.right = dfs(mid+1, right)</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力直觉：枚举所有 BST 形状再验证中序是否等于 nums——组合爆炸，不可行。</p>
<p class="thinking-step">2. 关键观察：有序数组就是 BST 的<strong>中序遍历</strong>；只要为每个连续子段选定一个根，左段全是左子树、右段全是右子树，BST 性质自动满足。</p>
<p class="thinking-step">3. 要「高度平衡」：子树节点数尽量对半分 → 每次取区间<strong>中点</strong>作根，左右子树规模差不超过 1，树高 O(log n)。</p>
<p class="thinking-step">4. 子问题同型：<code>dfs(left, right)</code> 只依赖区间边界，与 #105/#106 一样是分治建树，但无需哈希表——下标即中序位置。</p>
<p class="thinking-step">5. 示例 1：<code>[-10,-3,0,5,9]</code>，根 mid=2 值 0；左 <code>[-10,-3]</code> 根 -3；右 <code>[5,9]</code> 根 9，左子 5。</p>""",
        "code_steps": """<p class="code-step">1. 定义 <code>dfs(left, right)</code>：若 <code>left &gt; right</code> 返回 <code>null</code></p>
<p class="code-step">2. <code>mid = (left + right) // 2</code>，<code>root = TreeNode(nums[mid])</code></p>
<p class="code-step">3. <code>root.left = dfs(left, mid - 1)</code>，<code>root.right = dfs(mid + 1, right)</code></p>
<p class="code-step">4. 返回 <code>dfs(0, len(nums) - 1)</code> 作为整棵树的根</p>""",
        "code_python": """class Solution:
    def sortedArrayToBST(self, nums: list[int]) -> TreeNode | None:
        def dfs(left: int, right: int) -> TreeNode | None:
            if left > right:
                return None
            mid = (left + right) // 2
            node = TreeNode(nums[mid])
            node.left = dfs(left, mid - 1)
            node.right = dfs(mid + 1, right)
            return node

        return dfs(0, len(nums) - 1)""",
        "code_cpp": """class Solution {
    TreeNode* dfs(vector<int>& nums, int left, int right) {
        if (left > right) return nullptr;
        int mid = left + (right - left) / 2;
        auto* root = new TreeNode(nums[mid]);
        root->left = dfs(nums, left, mid - 1);
        root->right = dfs(nums, mid + 1, right);
        return root;
    }

public:
    TreeNode* sortedArrayToBST(vector<int>& nums) {
        return dfs(nums, 0, (int)nums.size() - 1);
    }
};
// 时间 O(n)，空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 取根用 <code>left</code> 或 <code>right</code> 而非中点：仍可能是合法 BST，但会退化成链，不满足「高度平衡」。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 右子树区间写成 <code>[mid, right]</code>：根已在 <code>mid</code>，右子树必须从 <code>mid + 1</code> 开始，否则会重复节点或破坏 BST。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 整数溢出写法：<code>mid = (left + right) / 2</code> 在 C++ 里建议 <code>left + (right - left) / 2</code>（本题数据范围通常无碍，养成习惯）。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单元素</div>
    <code>nums = [0] → 单节点根 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：两个元素</div>
    <code>nums = [1,3] → 根 3 左子 1，或根 1 右子 3</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：官方示例 1</div>
    <code>nums = [-10,-3,0,5,9] → 中点根 0，左右子树各再取中点</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：连续整数长链</div>
    <code>nums = [1..7] → 中点分治得近似满二叉树，高度 3</code>
</div>""",
    },

    "convert-sorted-list-to-binary-search-tree": {
        "type": "树分治",
        "difficulty": "中等",
        "frontend_id": "109",
        "title": "有序链表转换二叉搜索树",
        "time_complexity": "O(n)",
        "space_complexity": "O(n)（数组/节点存储；递归栈 O(log n)）",
        "description": """<p>给定一个单链表的头节点 <code>head</code>，其中的元素<strong>按升序排序</strong>，将其转换为<strong>高度平衡</strong>的二叉搜索树。</p>
<p>高度平衡二叉树指每个节点左右子树高度差不超过 1。节点数 <code>[0, 2×10<sup>4</sup>]</code>，值域 <code>[-10<sup>5</sup>, 10<sup>5</sup>]</code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：head = [-10,-3,0,5,9]</div>
    <div class="example-output">输出：[0,-3,9,-10,null,5]</div>
    <div class="example-explain">取中点 0 为根；左段 [-10,-3] 根 -3、左子 -10；右段 [5,9] 根 9、左子 5（与 #108 数组版同一棵平衡 BST）。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：head = []</div>
    <div class="example-output">输出：[]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>vals</code></td><td>list[int]</td><td><b>定义</b>：升序链表各节点值按遍历顺序存入的数组（等价于 BST 的中序序列）<br><b>维护</b>：建树前一次性扫完链表，之后只读<br><b>更新</b>：沿 <code>head</code> 走链表，<code>vals.append(node.val)</code> 直至 <code>null</code></td></tr>
    <tr><td><code>left, right</code></td><td>int</td><td><b>定义</b>：当前子树在 <code>vals</code> 上的闭区间下标<br><b>维护</b>：<code>left &gt; right</code> 表示空子树<br><b>更新</b>：根在 <code>mid</code> 后，左子 <code>[left, mid-1]</code>、右子 <code>[mid+1, right]</code></td></tr>
    <tr><td><code>mid</code></td><td>int</td><td><b>定义</b>：当前区间中点下标，值 <code>vals[mid]</code> 作为子树根<br><b>维护</b>：保证左右子树规模大致对半，树高 O(log n)<br><b>更新</b>：<code>mid = (left + right) // 2</code></td></tr>
    <tr><td><code>cur</code>（可选写法）</td><td>ListNode*</td><td><b>定义</b>：中序模拟时「下一个待写入 BST 的链表节点」<br><b>维护</b>：先递归建左子树会扫过左段链表，再取 <code>cur.val</code> 作根并 <code>cur = cur.next</code><br><b>更新</b>：仅在中序建树写法中使用，与 <code>vals[mid]</code> 角色对应</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 与 #108 相同：升序序列就是 BST 的中序；每次取区间中点作根，左段进左子树、右段进右子树，即得高度平衡 BST。</p>
<p class="thinking-step">2. 链表不能像数组一样 O(1) 按下标取「中点值」：暴力每层用快慢指针找子链表中点，可行但每层 O(n)，总复杂度 O(n log n)。</p>
<p class="thinking-step">3. 找重复：建树逻辑与 #108 完全一致，瓶颈只是「如何稳定拿到中点元素」。</p>
<p class="thinking-step">4. 实用落码：先 O(n) 扫链表写入数组 <code>vals</code>，再对 <code>vals</code> 跑 #108 的分治 <code>dfs(left, right)</code>，总时间 O(n)、实现清晰。</p>
<p class="thinking-step">5. 进阶：用全局 <code>cur</code> 指针按中序顺序「同步」扫链表并建树，可省数组、仍 O(n) 时间（先建左子树 → 取 cur 作根 → 建右子树）。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>head == null</code> 返回 <code>null</code>；否则遍历链表填入 <code>vals</code></p>
<p class="code-step">2. 定义 <code>dfs(left, right)</code>：<code>left &gt; right</code> 返回 <code>null</code></p>
<p class="code-step">3. <code>mid = (left + right) // 2</code>，<code>root = TreeNode(vals[mid])</code></p>
<p class="code-step">4. <code>root.left = dfs(left, mid - 1)</code>，<code>root.right = dfs(mid + 1, right)</code></p>
<p class="code-step">5. 返回 <code>dfs(0, len(vals) - 1)</code></p>""",
        "code_python": """class Solution:
    def sortedListToBST(self, head: ListNode | None) -> TreeNode | None:
        vals: list[int] = []
        while head:
            vals.append(head.val)
            head = head.next

        def dfs(left: int, right: int) -> TreeNode | None:
            if left > right:
                return None
            mid = (left + right) // 2
            node = TreeNode(vals[mid])
            node.left = dfs(left, mid - 1)
            node.right = dfs(mid + 1, right)
            return node

        return dfs(0, len(vals) - 1) if vals else None""",
        "code_cpp": """class Solution {
    TreeNode* dfs(vector<int>& vals, int left, int right) {
        if (left > right) return nullptr;
        int mid = left + (right - left) / 2;
        auto* root = new TreeNode(vals[mid]);
        root->left = dfs(vals, left, mid - 1);
        root->right = dfs(vals, mid + 1, right);
        return root;
    }

public:
    TreeNode* sortedListToBST(ListNode* head) {
        vector<int> vals;
        for (auto* p = head; p; p = p->next) vals.push_back(p->val);
        if (vals.empty()) return nullptr;
        return dfs(vals, 0, (int)vals.size() - 1);
    }
};
// 时间 O(n)，空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记空链表：未判 <code>head == null</code> 时 <code>dfs(0, -1)</code> 虽能返回 null，但显式处理更清晰。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 右子树区间写成 <code>[mid, right]</code>：根已在 <code>mid</code>，右子必须从 <code>mid + 1</code> 开始，否则会重复值或破坏 BST。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 每层快慢指针找中点却未截断链表：指针易混；若坚持链表分治，需明确子区间起止节点或改用中序 <code>cur</code> 写法。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空链表</div>
    <code>head = [] → null</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单节点</div>
    <code>head = [0] → 单节点根 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：官方示例 1</div>
    <code>[-10,-3,0,5,9] → vals 同序，中点根 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：两个节点</div>
    <code>head = [1,3] → 根 3 左子 1 或根 1 右子 3（均合法）</code>
</div>""",
    },

    "balanced-binary-tree": {
        "type": "树后序递归",
        "difficulty": "简单",
        "frontend_id": "110",
        "title": "平衡二叉树",
        "time_complexity": "O(n)",
        "space_complexity": "O(h)（递归栈，h 为树高；链状树最坏 O(n)）",
        "description": """<p>给定一个二叉树，判断它是否是<strong>平衡二叉树</strong>。</p>
<p>平衡二叉树是指：二叉树的每个节点的左右两个子树的<strong>高度差</strong>的绝对值不超过 1。</p>
<p>树中节点数在 <code>[0, 5000]</code> 内，节点值在 <code>[-10<sup>4</sup>, 10<sup>4</sup>]</code> 范围内。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：root = [3,9,20,null,null,15,7]</div>
    <div class="example-output">输出：true</div>
    <div class="example-explain">根左右子树高度分别为 1 与 2，差为 1；子树自身也平衡。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：root = [1,2,2,3,3,null,null,4,4]</div>
    <div class="example-output">输出：false</div>
    <div class="example-explain">节点 3 的左子树高度 2、右子树高度 0，差为 2，整棵树不平衡。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：root = []</div>
    <div class="example-output">输出：true</div>
    <div class="example-explain">空树视为平衡。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>dfs(node)</code></td><td>int</td><td><b>定义</b>：以 <code>node</code> 为根的子树若平衡则返回其<strong>高度</strong>（空树 0）；若已发现不平衡则返回 <code>-1</code> 作哨兵<br><b>维护</b>：后序汇总左右子树高度后，在<strong>当前节点</strong>处校验 <code>|left - right| ≤ 1</code><br><b>更新</b>：左右任一返回 <code>-1</code> 则向上传播 <code>-1</code>；否则 <code>return 1 + max(left, right)</code></td></tr>
    <tr><td><code>left, right</code></td><td>int</td><td><b>定义</b>：当前节点左、右子树的高度（由子递归 <code>dfs</code> 给出）<br><b>维护</b>：子树必须已平衡，否则值为 <code>-1</code>，父层不再计算差值<br><b>更新</b>：<code>left = dfs(node.left)</code>，<code>right = dfs(node.right)</code></td></tr>
    <tr><td><code>isBalanced(root)</code></td><td>bool</td><td><b>定义</b>：整棵树是否平衡<br><b>维护</b>：等价于「自顶向下一次 DFS 能否走完且从未触发哨兵」<br><b>更新</b>：<code>return dfs(root) != -1</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力直觉：对每个节点分别算左右子树高度（两次 #104），比较差值是否 ≤ 1，再递归左右孩子是否平衡——正确，但共享子树会被重复算高度，最坏 O(n²)。</p>
<p class="thinking-step">2. 重复在哪里？「子树是否平衡」与「子树高度」在同一次后序遍历里就能一并得出，不必为每个节点单独再起一套高度 DFS。</p>
<p class="thinking-step">3. 自底向上：后序先拿左右高度；若某侧已是 <code>-1</code>（子树已不平衡）直接向上传 <code>-1</code>；若 <code>|left-right| &gt; 1</code> 当前子树也不平衡，返回 <code>-1</code>；否则返回 <code>1 + max(left, right)</code> 供父节点使用。</p>
<p class="thinking-step">4. 示例 2：最深不平衡出现在节点 3，左高 2、右高 0，该层 <code>dfs</code> 返回 <code>-1</code>，一路传到根，<code>isBalanced</code> 为 false。</p>
<p class="thinking-step">5. 每个节点访问常数次，时间 O(n)；递归栈 O(h)。</p>""",
        "code_steps": """<p class="code-step">1. 定义 <code>dfs(node)</code>：若 <code>node</code> 为空返回 <code>0</code></p>
<p class="code-step">2. <code>left = dfs(node.left)</code>，若 <code>left == -1</code> 返回 <code>-1</code></p>
<p class="code-step">3. <code>right = dfs(node.right)</code>，若 <code>right == -1</code> 返回 <code>-1</code></p>
<p class="code-step">4. 若 <code>abs(left - right) &gt; 1</code> 返回 <code>-1</code>，否则 <code>return 1 + max(left, right)</code></p>
<p class="code-step">5. <code>isBalanced</code> 返回 <code>dfs(root) != -1</code></p>""",
        "code_python": """class Solution:
    def isBalanced(self, root: TreeNode | None) -> bool:
        def dfs(node: TreeNode | None) -> int:
            if not node:
                return 0
            left = dfs(node.left)
            if left == -1:
                return -1
            right = dfs(node.right)
            if right == -1:
                return -1
            if abs(left - right) > 1:
                return -1
            return 1 + max(left, right)

        return dfs(root) != -1""",
        "code_cpp": """class Solution {
    int dfs(TreeNode* node) {
        if (!node) return 0;
        int left = dfs(node->left);
        if (left == -1) return -1;
        int right = dfs(node->right);
        if (right == -1) return -1;
        if (std::abs(left - right) > 1) return -1;
        return 1 + std::max(left, right);
    }

public:
    bool isBalanced(TreeNode* root) {
        return dfs(root) != -1;
    }
};
// 时间 O(n)，空间 O(h)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 只检查根节点左右高度差：子树内部不平衡也会被判为 false，必须递归或在一次 DFS 里让子树结果参与判断。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 高度定义与 #104 不一致：本题高度是节点层数（空 0、单节点 1），差值比较要用同一套定义。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 发现不平衡仍继续算高度：应尽早返回哨兵 <code>-1</code>，避免无意义遍历（朴素双 DFS 虽能过中小数据，但面试应写 O(n) 版）。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空树</div>
    <code>root = [] → true</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单节点</div>
    <code>root = [1] → true</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：官方示例 1（平衡）</div>
    <code>root = [3,9,20,null,null,15,7] → true</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：官方示例 2（不平衡）</div>
    <code>root = [1,2,2,3,3,null,null,4,4] → false</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：仅根不平衡、一侧为空</div>
    <code>root = [1,2,null,3,null,4] → false（左链深度 &gt; 1）</code>
</div>""",
    },

    "minimum-depth-of-binary-tree": {
        "type": "树层序BFS",
        "difficulty": "简单",
        "frontend_id": "111",
        "title": "二叉树的最小深度",
        "time_complexity": "O(n)",
        "space_complexity": "O(w)（BFS 队列宽度，最坏 O(n)；DFS 递归栈 O(h)）",
        "description": """<p>给定一个二叉树，找出其<strong>最小深度</strong>。</p>
<p>最小深度是从根节点到最近<strong>叶子节点</strong>的最短路径上的<strong>节点数量</strong>。</p>
<p><strong>说明：</strong>叶子节点是指没有子节点的节点。</p>
<p>树中节点数的范围在 <code>[0, 10<sup>5</sup>]</code> 内，节点值在 <code>[-1000, 1000]</code> 范围内。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：root = [3,9,20,null,null,15,7]</div>
    <div class="example-output">输出：2</div>
    <div class="example-explain">最近叶子是 9，路径 3 → 9，共 2 个节点（不是走到 15/7 的更深路径）。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：root = [2,null,3,null,4,null,5,null,6]</div>
    <div class="example-output">输出：5</div>
    <div class="example-explain">唯一叶子是 6，沿右链深度为 5。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：root = []</div>
    <div class="example-output">输出：0</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>q</code></td><td>队列</td><td><b>定义</b>：待扩展的节点，元素为 <code>(node, depth)</code>，<code>depth</code> 为从根到该节点的节点数<br><b>维护</b>：按层从近到远扩展，保证<strong>第一次</strong>弹出的叶子即全局最近叶子<br><b>更新</b>：根入队 <code>(root, 1)</code>；非叶子将孩子以 <code>depth + 1</code> 入队</td></tr>
    <tr><td><code>node, depth</code></td><td>TreeNode*, int</td><td><b>定义</b>：当前处理的节点及其到根的路径长度<br><b>维护</b>：仅当 <code>node</code> 为叶子（左右皆空）时，<code>depth</code> 才是合法答案候选<br><b>更新</b>：每轮 <code>pop</code> 队首；遇叶子立即 <code>return depth</code></td></tr>
    <tr><td><code>minDepth(root)</code>（DFS）</td><td>int</td><td><b>定义</b>：子树 <code>root</code> 到最近叶子的最小深度；空树 0<br><b>维护</b>：单子树时必须沿<strong>有孩子的那一侧</strong>走下去，不能把缺失侧当深度 0 参与 <code>min</code><br><b>更新</b>：双孩子 <code>1 + min(左, 右)</code>；仅左/仅右则 <code>1 + minDepth(非空侧)</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力直觉：枚举所有根到叶子的路径，取最短节点数——正确，但共享前缀会被重复走，可优化。</p>
<p class="thinking-step">2. 与 #104 最大深度的差别：最大深度可以对空子树当 0 取 <code>max</code>；最小深度必须到<strong>叶子</strong>，若只有一侧有子树，不能走「空侧深度 0」那条假路径。</p>
<p class="thinking-step">3. BFS 按层扩展：离根近的层先处理，<strong>第一个遇到的叶子</strong>的深度就是答案（示例 1 先在深度 2 遇到 9，不必再等 15/7）。</p>
<p class="thinking-step">4. DFS 后序：叶子返回 1；仅左或仅右时返回 <code>1 + minDepth(非空子树)</code>；双非空才 <code>1 + min(左, 右)</code>。错写 <code>1 + min(left, right)</code> 且空子树返回 0 时，<code>[1,null,2]</code> 会错成 1。</p>
<p class="thinking-step">5. 每个节点入队/访问常数次，时间 O(n)；BFS 队列最坏 O(n)。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>root</code> 为空，返回 <code>0</code></p>
<p class="code-step">2. 队列 <code>q = [(root, 1)]</code></p>
<p class="code-step">3. 循环：弹出 <code>(node, depth)</code>；若 <code>node</code> 为叶子，<code>return depth</code></p>
<p class="code-step">4. 若有左/右孩子，分别以 <code>depth + 1</code> 入队</p>
<p class="code-step">5. （DFS 备选）单子树分支单独递归，双非空再取 <code>min</code></p>""",
        "code_python": """from collections import deque

class Solution:
    def minDepth(self, root: TreeNode | None) -> int:
        if not root:
            return 0
        q = deque([(root, 1)])
        while q:
            node, depth = q.popleft()
            if not node.left and not node.right:
                return depth
            if node.left:
                q.append((node.left, depth + 1))
            if node.right:
                q.append((node.right, depth + 1))
        return 0""",
        "code_cpp": """class Solution {
public:
    int minDepth(TreeNode* root) {
        if (!root) return 0;
        std::queue<std::pair<TreeNode*, int>> q;
        q.push({root, 1});
        while (!q.empty()) {
            auto [node, depth] = q.front();
            q.pop();
            if (!node->left && !node->right)
                return depth;
            if (node->left)
                q.push({node->left, depth + 1});
            if (node->right)
                q.push({node->right, depth + 1});
        }
        return 0;
    }
};
// 时间 O(n)，空间 O(w)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 照搬 #104：<code>1 + min(maxDepth(left), maxDepth(right))</code> 且空子树返回 0——对 <code>[1,null,2]</code> 会得到 1，正确答案是 2。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 把「仅有单孩子的节点」当叶子：必须左右都空才算叶子，否则还要继续向下。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> DFS 在双非空与单子树分支混用同一公式：缺一侧时只能递归非空侧，不能对空侧取深度 0 再 <code>min</code>。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空树</div>
    <code>root = [] → 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单节点（叶子）</div>
    <code>root = [1] → 1</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：官方示例 1</div>
    <code>root = [3,9,20,null,null,15,7] → 2</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：右倾链（示例 2）</div>
    <code>root = [2,null,3,null,4,null,5,null,6] → 5</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：单孩子陷阱</div>
    <code>root = [1,null,2] → 2</code>（勿写成 1）
</div>""",
    },

    "path-sum": {
        "type": "树前序递归",
        "difficulty": "简单",
        "frontend_id": "112",
        "title": "路径总和",
        "time_complexity": "O(n)",
        "space_complexity": "O(h)（递归栈深度，最坏 O(n)）",
        "description": """<p>给你二叉树的根节点 <code>root</code> 和一个表示目标和的整数 <code>targetSum</code>。判断该树中是否存在 <strong>根节点到叶子节点</strong> 的路径，这条路径上所有节点值相加等于 <code>targetSum</code>。若存在返回 <code>true</code>，否则 <code>false</code>。</p>
<p><strong>叶子节点</strong> 是指没有子节点的节点。</p>
<p>树中节点数目 <code>[0, 5000]</code>，节点值与 <code>targetSum</code> 均在 <code>[-1000, 1000]</code> 范围内。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：root = [5,4,8,11,null,13,4,7,2,null,null,null,1], targetSum = 22</div>
    <div class="example-output">输出：true</div>
    <div class="example-explain">路径 5 → 4 → 11 → 2，节点值之和为 22。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：root = [1,2,3], targetSum = 5</div>
    <div class="example-output">输出：false</div>
    <div class="example-explain">根到叶路径和分别为 3 与 4，没有等于 5 的。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：root = [], targetSum = 0</div>
    <div class="example-output">输出：false</div>
    <div class="example-explain">空树不存在根到叶子的路径。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>rem</code></td><td>int</td><td><b>定义</b>：从当前节点走到某条<strong>叶子</strong>时，路径上<strong>尚未凑满</strong>的目标和（还差多少）<br><b>维护</b>：进入节点前 <code>rem</code> 表示「含当前节点值后整条路径应等于原 target」的剩余量；在节点处先 <code>rem -= node.val</code><br><b>更新</b>：递归左/右孩子时传入同一 <code>rem</code>；在叶子处判定 <code>rem == 0</code></td></tr>
    <tr><td><code>node</code></td><td>TreeNode*</td><td><b>定义</b>：DFS 当前访问的节点，从根沿一条路径向下<br><b>维护</b>：只有<strong>左右皆空</strong>的节点才允许做「路径结束」判断；中间节点不能因 <code>rem==0</code> 提前返回 true<br><b>更新</b>：先处理当前节点扣减 <code>rem</code>，再递归 <code>left</code> / <code>right</code>，用 <code>or</code> 合并是否存在合法路径</td></tr>
    <tr><td><code>hasPathSum(root, targetSum)</code></td><td>bool</td><td><b>定义</b>：以 <code>root</code> 为起点的子树中，是否存在根到叶路径和等于传入的 <code>targetSum</code><br><b>维护</b>：空节点无路径，恒 false；答案 = 左子树或右子树中任一侧为 true<br><b>更新</b>：顶层调用 <code>dfs(root, targetSum)</code>，初始 <code>rem</code> 即为全局目标和</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力直觉：枚举每条根到叶的路径，把节点值加起来与 <code>targetSum</code> 比较——正确，但路径共享前缀会被重复遍历。</p>
<p class="thinking-step">2. 重复在哪里？每往下走一层，都是在问「子树里有没有一条到叶的路径，其和等于<strong>已经扣掉祖先后的剩余目标</strong>」——子问题与整题同型。</p>
<p class="thinking-step">3. 前序递推：到节点 <code>u</code> 时先把 <code>rem -= u.val</code>；若 <code>u</code> 是叶子且 <code>rem == 0</code> 则成功；否则向非空孩子继续传同一个 <code>rem</code>。</p>
<p class="thinking-step">4. 易错点：在<strong>非叶子</strong>上看到 <code>rem == 0</code> 就返回 true（例如目标 0 但中间节点值为 0）——题目要求路径必须到叶子，中间不能停。</p>
<p class="thinking-step">5. 每个节点访问常数次，时间 O(n)；递归栈 O(h)。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>root</code> 为空，返回 <code>false</code></p>
<p class="code-step">2. 定义 <code>dfs(node, rem)</code>：<code>rem -= node.val</code></p>
<p class="code-step">3. 若 <code>node</code> 为叶子，返回 <code>rem == 0</code></p>
<p class="code-step">4. 否则返回 <code>dfs(left, rem) or dfs(right, rem)</code>（空孩子由 <code>not node</code> 分支处理为 false）</p>
<p class="code-step">5. 对外接口：<code>return dfs(root, targetSum)</code></p>""",
        "code_python": """class Solution:
    def hasPathSum(self, root: TreeNode | None, targetSum: int) -> bool:
        def dfs(node: TreeNode | None, rem: int) -> bool:
            if not node:
                return False
            rem -= node.val
            if not node.left and not node.right:
                return rem == 0
            return dfs(node.left, rem) or dfs(node.right, rem)

        return dfs(root, targetSum)""",
        "code_cpp": """class Solution {
public:
    bool hasPathSum(TreeNode* root, int targetSum) {
        return dfs(root, targetSum);
    }

private:
    bool dfs(TreeNode* node, int rem) {
        if (!node) return false;
        rem -= node->val;
        if (!node->left && !node->right)
            return rem == 0;
        return dfs(node->left, rem) || dfs(node->right, rem);
    }
};
// 时间 O(n)，空间 O(h)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 未到叶子就判成功：在中间节点 <code>rem == 0</code> 也返回 true，违反「根到<strong>叶</strong>」定义。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 把「空子树」当叶子：单节点树时根就是叶子；有孩子时即使一侧为空也不能在根处直接比较 <code>targetSum == root.val</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 先递归再扣减节点值：应在访问当前节点时更新 <code>rem</code>，否则叶子判定与路径前缀不一致。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空树</div>
    <code>root = [], targetSum = 0 → false</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单节点匹配</div>
    <code>root = [1], targetSum = 1 → true</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：单节点不匹配</div>
    <code>root = [1], targetSum = 0 → false</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：官方示例 1</div>
    <code>root = [5,4,8,11,null,13,4,7,2,null,null,null,1], targetSum = 22 → true</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：官方示例 2</div>
    <code>root = [1,2,3], targetSum = 5 → false</code>
</div>""",
    },

    "path-sum-ii": {
        "type": "树前序递归",
        "difficulty": "中等",
        "frontend_id": "113",
        "title": "路径总和 II",
        "time_complexity": "O(n²)（最坏每条路径拷贝 O(h)，共 O(n) 个节点）",
        "space_complexity": "O(h)（递归栈 + 当前 path，不计输出）",
        "description": """<p>给你二叉树的根节点 <code>root</code> 和一个整数目标和 <code>targetSum</code>，找出所有 <strong>从根节点到叶子节点</strong> 路径总和等于给定目标和的路径。</p>
<p><strong>叶子节点</strong> 是指没有子节点的节点。</p>
<p>树中节点总数在范围 <code>[0, 5000]</code> 内，节点值与 <code>targetSum</code> 均在 <code>[-1000, 1000]</code> 范围内。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：root = [5,4,8,11,null,13,4,7,2,null,null,5,1], targetSum = 22</div>
    <div class="example-output">输出：[[5,4,11,2],[5,8,4,5]]</div>
    <div class="example-explain">两条根到叶路径和均为 22：5→4→11→2 与 5→8→4→5。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：root = [1,2,3], targetSum = 5</div>
    <div class="example-output">输出：[]</div>
    <div class="example-explain">根到叶路径和为 3 与 4，没有等于 5 的。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：root = [1,2], targetSum = 0</div>
    <div class="example-output">输出：[]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>path</code></td><td>list&lt;int&gt;</td><td><b>定义</b>：从根到当前 DFS 节点的节点值序列（不含尚未访问的孩子）<br><b>维护</b>：进入节点前 <code>append(node.val)</code>，离开该子树前 <code>pop()</code> 撤销<br><b>更新</b>：前序「选当前点 → 递归孩子 → 撤销」；只在<strong>叶子</strong>且 <code>rem==0</code> 时把 <code>path[:]</code> 记入答案</td></tr>
    <tr><td><code>rem</code></td><td>int</td><td><b>定义</b>：沿当前 <code>path</code> 走到叶子时，路径和还差多少才等于原 <code>targetSum</code><br><b>维护</b>：每进入节点 <code>rem -= node.val</code>；传给左右孩子的是扣减后的同一 <code>rem</code><br><b>更新</b>：与 #112 相同：仅叶子允许用 <code>rem == 0</code> 判定成功，中间节点不能提前收集</td></tr>
    <tr><td><code>ans</code></td><td>list&lt;list&lt;int&gt;&gt;</td><td><b>定义</b>：所有满足条件的根到叶路径集合<br><b>维护</b>：DFS 过程中只追加完整路径的副本，不存前缀<br><b>更新</b>：<code>if 叶子 and rem==0: ans.append(path[:])</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力直觉：枚举每条根到叶的路径，把节点值列出来并求和，等于 <code>targetSum</code> 就加入答案——与 #112 判断「是否存在」同型，只是要<strong>收集全部</strong>合法路径。</p>
<p class="thinking-step">2. 重复在哪里？共享前缀的多条路径会在同一祖先上重复维护「当前路径序列」和「剩余目标和」——适合一条 DFS 上用公共 <code>path</code>，分叉时回溯撤销。</p>
<p class="thinking-step">3. 前序 + 回溯：到节点 <code>u</code> 时 <code>path.append(u.val)</code>、<code>rem -= u.val</code>；若 <code>u</code> 是叶子且 <code>rem==0</code> 则 <code>ans.append(path[:])</code>；否则递归非空孩子；返回前 <code>path.pop()</code>。</p>
<p class="thinking-step">4. 与 #112 的差异：不能一发现 <code>rem==0</code> 就停——必须到叶子；也不能只返回 bool，要在叶子层拷贝整条 <code>path</code>。</p>
<p class="thinking-step">5. 每个节点进出各一次，时间 O(n)；输出路径总长最坏 O(n²)，递归栈 O(h)。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>root</code> 为空，返回 <code>[]</code></p>
<p class="code-step">2. 定义 <code>dfs(node, rem, path)</code>：空节点直接返回</p>
<p class="code-step">3. <code>path.append(node.val)</code>，<code>rem -= node.val</code></p>
<p class="code-step">4. 若 <code>node</code> 为叶子且 <code>rem == 0</code>，<code>ans.append(path[:])</code></p>
<p class="code-step">5. 否则分别 <code>dfs(left, rem, path)</code>、<code>dfs(right, rem, path)</code></p>
<p class="code-step">6. 回溯：<code>path.pop()</code>；对外 <code>dfs(root, targetSum, [])</code> 后返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def pathSum(self, root: TreeNode | None, targetSum: int) -> list[list[int]]:
        ans: list[list[int]] = []

        def dfs(node: TreeNode | None, rem: int, path: list[int]) -> None:
            if not node:
                return
            path.append(node.val)
            rem -= node.val
            if not node.left and not node.right and rem == 0:
                ans.append(path[:])
            else:
                dfs(node.left, rem, path)
                dfs(node.right, rem, path)
            path.pop()

        if root:
            dfs(root, targetSum, [])
        return ans""",
        "code_cpp": """class Solution {
public:
    vector<vector<int>> pathSum(TreeNode* root, int targetSum) {
        vector<vector<int>> ans;
        vector<int> path;
        dfs(root, targetSum, path, ans);
        return ans;
    }

private:
    void dfs(TreeNode* node, int rem, vector<int>& path, vector<vector<int>>& ans) {
        if (!node) return;
        path.push_back(node->val);
        rem -= node->val;
        if (!node->left && !node->right && rem == 0)
            ans.push_back(path);
        else {
            dfs(node->left, rem, path, ans);
            dfs(node->right, rem, path, ans);
        }
        path.pop_back();
    }
};
// 时间 O(n²) 最坏（路径拷贝），空间 O(h)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 未到叶子就收集：在中间节点 <code>rem == 0</code> 就把 <code>path</code> 加入答案，违反题意。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记回溯 <code>pop</code>：兄弟分支会带上上一分支的节点值，路径串掉。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> <code>ans.append(path)</code> 而非副本：后续 <code>pop</code> 会改动已存入的结果，必须用 <code>path[:]</code> 或 C++ 里 push 当前 vector 副本。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空树</div>
    <code>root = [], targetSum = 0 → []</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单节点匹配</div>
    <code>root = [5], targetSum = 5 → [[5]]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：官方示例 1（两条路径）</div>
    <code>targetSum = 22 → [[5,4,11,2],[5,8,4,5]]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：官方示例 2</div>
    <code>root = [1,2,3], targetSum = 5 → []</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：负值节点</div>
    <code>root = [-2,null,-3], targetSum = -5 → [[-2,-3]]</code>（路径和可为负，<code>rem</code> 仍按减法递推）
</div>""",
    },

    "flatten-binary-tree-to-linked-list": {
        "type": "树后序递归",
        "difficulty": "中等",
        "frontend_id": "114",
        "title": "二叉树展开为链表",
        "time_complexity": "O(n)",
        "space_complexity": "O(h)（递归栈；链状树最坏 O(n)）",
        "description": """<p>给你二叉树的根结点 <code>root</code>，请你将它展开为一个单链表：</p>
<ul>
<li>展开后的单链表同样使用 <code>TreeNode</code>，其中 <code>right</code> 子指针指向链表中下一个结点，左子指针始终为 <code>null</code>。</li>
<li>展开后的单链表应与二叉树<strong>先序遍历</strong>顺序相同。</li>
</ul>
<p>树中结点数在 <code>[0, 2000]</code> 内，节点值在 <code>[-100, 100]</code> 范围内。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：root = [1,2,5,3,4,null,6]</div>
    <div class="example-output">输出：[1,null,2,null,3,null,4,null,5,null,6]</div>
    <div class="example-explain">先序 1→2→3→4→5→6，全部挂在 <code>right</code> 上，<code>left</code> 均为空。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：root = []</div>
    <div class="example-output">输出：[]</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：root = [0]</div>
    <div class="example-output">输出：[0]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>prev</code></td><td>TreeNode | null</td><td><b>定义</b>：在「已拼接好的链表」里，<strong>当前正在处理的节点</strong>在先序中的<strong>下一个</strong>结点（更靠右/更靠后访问）<br><b>维护</b>：DFS 从右子树到左子树再到根，<code>prev</code> 始终是已处理后缀的头结点<br><b>更新</b>：每处理完 <code>node</code> 后 <code>prev = node</code>；处理前令 <code>node.right = prev</code>、<code>node.left = null</code></td></tr>
    <tr><td><code>dfs(node)</code></td><td>void</td><td><b>定义</b>：把以 <code>node</code> 为根的子树展开并接到全局 <code>prev</code> 链前面<br><b>维护</b>：访问顺序为<strong>右 → 左 → 根</strong>（与先序相反的「后序」），保证根最后连上已拼好的右子树+左子树链<br><b>更新</b>：空节点返回；否则 <code>dfs(right)</code>、<code>dfs(left)</code>，再改指针并更新 <code>prev</code></td></tr>
    <tr><td><code>root</code></td><td>TreeNode | null</td><td><b>定义</b>：输入输出同一棵树的根；展开后整棵树变成沿 <code>right</code> 的单链<br><b>维护</b>：函数无返回值，原地改指针<br><b>更新</b>：调用 <code>dfs(root)</code> 后从 <code>root</code> 沿 <code>right</code> 即为先序序列</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力直觉：先按先序把节点指针收集到数组，再第二遍把每个点的 <code>left</code> 置空、<code>right</code> 指向下一个——正确，但额外 O(n) 空间。</p>
<p class="thinking-step">2. 重复在哪里？先序里「当前点的下一个」一定是：若有左子则左根，否则右子，否则回溯后的父的右子……可以在一次 DFS 里用「下一个是谁」直接改链，不必存数组。</p>
<p class="thinking-step">3. 倒着拼链表：若已知先序中 <code>node</code> 之后的整段已变成单链头 <code>prev</code>，则令 <code>node.right = prev</code>、<code>node.left = null</code>，<code>node</code> 成为新头。要<strong>先</strong>知道 <code>node</code> 后面的结点，访问顺序必须是<strong>右子树 → 左子树 → 根</strong>。</p>
<p class="thinking-step">4. 示例 1：处理 6 时 <code>prev=null</code>；5 连 6；4 连 5；… 最后 1 连 2，得到 1→2→3→4→5→6。</p>
<p class="thinking-step">5. 进阶 O(1) 空间可用迭代「找左子树前驱接右子树」写法；本页用 <code>prev</code> 后序 DFS，时间 O(n)、栈 O(h)。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>root</code> 为空，直接返回</p>
<p class="code-step">2. 定义外层可变 <code>prev = None</code>（或类成员 <code>self.prev</code>）</p>
<p class="code-step">3. <code>dfs(node)</code>：空则返回；先 <code>dfs(node.right)</code>，再 <code>dfs(node.left)</code></p>
<p class="code-step">4. <code>node.right = prev</code>，<code>node.left = None</code>，<code>prev = node</code></p>
<p class="code-step">5. 对 <code>root</code> 调用 <code>dfs</code>，不返回值</p>""",
        "code_python": """class Solution:
    def flatten(self, root: TreeNode | None) -> None:
        prev: TreeNode | None = None

        def dfs(node: TreeNode | None) -> None:
            nonlocal prev
            if not node:
                return
            dfs(node.right)
            dfs(node.left)
            node.right = prev
            node.left = None
            prev = node

        dfs(root)""",
        "code_cpp": """class Solution {
    TreeNode* prev = nullptr;

    void dfs(TreeNode* node) {
        if (!node) return;
        dfs(node->right);
        dfs(node->left);
        node->right = prev;
        node->left = nullptr;
        prev = node;
    }

public:
    void flatten(TreeNode* root) {
        prev = nullptr;
        dfs(root);
    }
};
// 时间 O(n)，空间 O(h)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 按先序「根-左-右」直接递归改 <code>right</code>：还没处理完左子树就覆盖 <code>right</code> 指针，子树丢失——必须先处理右再左再根，或先用数组/栈。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记 <code>node.left = nullptr</code>：展开后仍保留左孩子，不符合「单链表、left 全为空」。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 把 <code>prev</code> 当局部变量却在递归层各自新建：必须用 <code>nonlocal</code> / 成员变量，保证全树共享同一条「已拼后缀」。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空树</div>
    <code>root = [] → []</code>（<code>dfs</code> 不修改）</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单节点</div>
    <code>root = [0] → [0]</code>（<code>left</code>、<code>right</code> 均为空）</div>
<div class="edge-case">
    <div class="edge-label">Case 3：只有左链</div>
    <code>root = [1,2,null,3] → 先序 1,2,3 全在 right 上</code></div>
<div class="edge-case">
    <div class="edge-label">Case 4：官方示例 1</div>
    <code>[1,2,5,3,4,null,6] → 1→2→3→4→5→6</code></div>
<div class="edge-case">
    <div class="edge-label">Case 5：只有右子</div>
    <code>root = [1,null,2,null,3] → 1→2→3</code>（<code>dfs</code> 仍先右后左后根）</div>""",
    },

    "distinct-subsequences": {
        "type": "二维DP",
        "difficulty": "困难",
        "frontend_id": "115",
        "title": "不同的子序列",
        "time_complexity": "O(m × n)（<code>m=len(s)</code>，<code>n=len(t)</code>）",
        "space_complexity": "O(m × n)（二维 <code>dp</code>；可滚动为一维 <code>O(n)</code>）",
        "description": """<p>给你两个字符串 <code>s</code> 和 <code>t</code>，统计并返回在 <code>s</code> 的 <strong>子序列</strong> 中 <code>t</code> 出现的个数。</p>
<p>测试用例保证结果在 32 位有符号整数范围内。</p>
<p><code>1 ≤ s.length, t.length ≤ 1000</code>，<code>s</code> 和 <code>t</code> 由英文字母组成。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：s = "rabbbit", t = "rabbit"</div>
    <div class="example-output">输出：3</div>
    <div class="example-explain">三种方案：<code><strong><u>rabb</u></strong>b<strong><u>it</u></strong></code>、<code><strong><u>ra</u></strong>b<strong><u>bbit</u></strong></code>、<code><strong><u>rab</u></strong>b<strong><u>bit</u></strong></code>（下划线为选中的子序列字符）。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：s = "babgbag", t = "bag"</div>
    <div class="example-output">输出：5</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>dp[i][j]</code></td><td>int[][]</td><td><b>定义</b>：<code>s</code> 的前 <code>i</code> 个字符里，能选出多少种<strong>不同下标</strong>的子序列，使其恰好等于 <code>t</code> 的前 <code>j</code> 个字符<br><b>维护</b>：只依赖更短前缀 <code>dp[i-1][·]</code>；当 <code>s[i-1]==t[j-1]</code> 时可「用这一位配对 <code>t[j-1]</code>」或「跳过 <code>s[i-1]</code>」<br><b>更新</b>：字符相等时 <code>dp[i][j]=dp[i-1][j-1]+dp[i-1][j]</code>；不等时 <code>dp[i][j]=dp[i-1][j]</code>；答案 <code>dp[m][n]</code></td></tr>
    <tr><td><code>i, j</code></td><td>int</td><td><b>定义</b>：已考虑的 <code>s</code> 前缀长度、已匹配的 <code>t</code> 前缀长度，范围 <code>0..m</code>、<code>0..n</code><br><b>维护</b>：<code>j=0</code> 表示 <code>t</code> 为空串，任意 <code>s</code> 前缀都有且仅有 1 种取法（全不选）<br><b>更新</b>：双重循环 <code>i=1..m</code>、<code>j=1..n</code>；<code>dp[0][j&gt;0]=0</code></td></tr>
    <tr><td><code>m, n</code></td><td>int</td><td><b>定义</b>：<code>len(s)</code>、<code>len(t)</code><br><b>维护</b>：若 <code>m&lt;n</code> 则答案必为 0（<code>t</code> 比 <code>s</code> 长无法完全匹配）<br><b>更新</b>：只读；结果在 32 位整数内</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：从 <code>s</code> 里递归选/不选每一位，拼出与 <code>t</code> 相同的子序列并计数——正确，但 <code>2^m</code> 量级，长度上千必超时。</p>
<p class="thinking-step">2. 重复在哪里？进度只取决于「已扫过 <code>s</code> 前几个字符、已匹配 <code>t</code> 前几个字符」，与具体选了哪些下标无关；同一对 <code>(i,j)</code> 会被大量路径重复访问。</p>
<p class="thinking-step">3. 子问题：设 <code>dp[i][j]</code> 为 <code>s[0..i-1]</code> 中子序列等于 <code>t[0..j-1]</code> 的方案数。扫到 <code>s[i-1]</code> 时：若与 <code>t[j-1]</code> 不同，只能跳过 → <code>dp[i][j]=dp[i-1][j]</code>；若相同，可跳过（<code>dp[i-1][j]</code>）或用这一对配对（<code>dp[i-1][j-1]</code>），相加。</p>
<p class="thinking-step">4. 手推示例 1 一角：<code>s="rabbbit"</code>、<code>t="rabbit"</code>。多出来的 <code>b</code> 会在「跳过 / 选用」之间产生分叉；三个 <code>b</code> 中选两个的不同组合正是额外计数来源，DP 的「加 <code>dp[i-1][j-1]</code>」就是在累加「在这里结束 <code>t</code> 的某一前缀」的路径数。</p>
<p class="thinking-step">5. 边界：<code>dp[i][0]=1</code>（空 <code>t</code> 只有一种取法）；<code>dp[0][j&gt;0]=0</code>。与 LCS/编辑距离同属双串二维 DP，但本题是<strong>计数</strong>而非最值，相等字符时是<strong>加法</strong>不是 <code>max</code>。</p>""",
        "code_steps": """<p class="code-step">1. <code>m,n = len(s), len(t)</code>；建 <code>(m+1)×(n+1)</code> 整型表</p>
<p class="code-step">2. 初始化 <code>dp[i][0]=1</code>（<code>i=0..m</code>），<code>dp[0][j]=0</code>（<code>j=1..n</code>）</p>
<p class="code-step">3. 对 <code>i=1..m</code>、<code>j=1..n</code>：若 <code>s[i-1]==t[j-1]</code>，<code>dp[i][j]=dp[i-1][j-1]+dp[i-1][j]</code></p>
<p class="code-step">4. 否则 <code>dp[i][j]=dp[i-1][j]</code></p>
<p class="code-step">5. 返回 <code>dp[m][n]</code>（注意用 64 位累加再转 int，防中间溢出）</p>""",
        "code_python": """class Solution:
    def numDistinct(self, s: str, t: str) -> int:
        m, n = len(s), len(t)
        dp = [[0] * (n + 1) for _ in range(m + 1)]
        for i in range(m + 1):
            dp[i][0] = 1  # 空 t：一种取法（全不选）
        for i in range(1, m + 1):
            for j in range(1, n + 1):
                if s[i - 1] == t[j - 1]:
                    dp[i][j] = dp[i - 1][j - 1] + dp[i - 1][j]
                else:
                    dp[i][j] = dp[i - 1][j]
        return dp[m][n]""",
        "code_cpp": """class Solution {
public:
    int numDistinct(string s, string t) {
        int m = s.size(), n = t.size();
        vector<vector<long long>> dp(m + 1, vector<long long>(n + 1, 0));
        for (int i = 0; i <= m; ++i) dp[i][0] = 1;
        for (int i = 1; i <= m; ++i) {
            for (int j = 1; j <= n; ++j) {
                if (s[i - 1] == t[j - 1])
                    dp[i][j] = dp[i - 1][j - 1] + dp[i - 1][j];
                else
                    dp[i][j] = dp[i - 1][j];
            }
        }
        return (int)dp[m][n];
    }
};
// 时间 O(mn)，空间 O(mn)；可压成 O(n) 滚动""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 字符相等时写成 <code>dp[i][j]=dp[i-1][j-1]</code> 漏掉「跳过当前 <code>s[i-1]</code>」的 <code>dp[i-1][j]</code>，示例 1 会少计多 <code>b</code> 的分支。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 边界搞反：<code>dp[0][j]=0</code>（<code>j&gt;0</code>）、<code>dp[i][0]=1</code>；把第一行也设成 1 或把第一列当 0 都会错。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 与「最长公共子序列」混淆：LCS 求长度用 <code>max</code>；本题求<strong>方案个数</strong>，匹配字符时是<strong>相加</strong>两种决策的路径数。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：t 为空</div>
    <code>s 任意非空 → 1</code>（只选空子序列一种）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：s 比 t 短</div>
    <code>s="ab", t="abc" → 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：完全相同</div>
    <code>s="abc", t="abc" → 1</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：重复字符分叉</div>
    <code>s="aaa", t="a" → 3</code>（三个 <code>a</code> 各可选一次）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：官方示例 2</div>
    <code>s="babgbag", t="bag" → 5</code>
</div>""",
    },

    "populating-next-right-pointers-in-each-node": {
        "type": "树层序BFS",
        "difficulty": "中等",
        "frontend_id": "116",
        "title": "填充每个节点的下一个右侧节点指针",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)（已建好的 next 链层序遍历；BFS 队列版 O(w)）",
        "description": """<p>给定一个<strong>完美二叉树</strong>（所有叶子在同一层、每个父节点都有两个孩子），节点定义含 <code>val, left, right, next</code>。请填充每个 <code>next</code>，使其指向<strong>同一层</strong>的下一个右侧节点；若无右侧邻居则置 <code>NULL</code>。初始时所有 <code>next</code> 均为 <code>NULL</code>。</p>
<p><strong>进阶：</strong>只能使用常量级额外空间（递归栈不算额外空间）。</p>
<p>节点数 <code>[0, 2<sup>12</sup>-1]</code>，<code>-1000 ≤ val ≤ 1000</code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：root = [1,2,3,4,5,6,7]</div>
    <div class="example-output">输出：[1,#,2,3,#,4,5,6,7,#]</div>
    <div class="example-explain">层序序列化中 <code>#</code> 表示每层结束；同一层由 <code>next</code> 横向串联（1→2→3，4→5→6→7）。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：root = []</div>
    <div class="example-output">输出：[]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>leftmost</code></td><td>Node*</td><td><b>定义</b>：当前正在处理的<strong>层</strong>的最左节点，初始为 <code>root</code><br><b>维护</b>：每处理完一整层后，下一层的最左节点一定是 <code>leftmost.left</code>（完美树每层满）<br><b>更新</b>：内层 <code>while curr</code> 结束后令 <code>leftmost = leftmost.left</code>；若无左孩子则整棵树已处理完</td></tr>
    <tr><td><code>curr</code></td><td>Node*</td><td><b>定义</b>：在当前层从左到右行走的指针，沿已填好的 <code>next</code> 前进<br><b>维护</b>：访问顺序与层序从左到右一致，且<strong>先</strong>用 <code>curr</code> 连好下一层的 <code>next</code>，再 <code>curr = curr.next</code><br><b>更新</b>：每轮：<code>curr.left.next = curr.right</code>；若 <code>curr.next</code> 非空则 <code>curr.right.next = curr.next.left</code></td></tr>
    <tr><td><code>prev</code>（BFS 版）</td><td>Node*</td><td><b>定义</b>：队列扩展时，本层已出队节点中的「上一个」节点<br><b>维护</b>：与 <code>node</code> 同层时 <code>prev.next = node</code>；换层时重置为 <code>NULL</code><br><b>更新</b>：每出队一个节点后 <code>prev = node</code>；层末 <code>prev</code> 的 <code>next</code> 保持 <code>NULL</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力直觉：层序 BFS，用队列按层收集节点，每层从左到右依次 <code>prev.next = curr</code>——正确，但队列最坏 O(n) 额外空间，不满足进阶的 O(1) 要求。</p>
<p class="thinking-step">2. 重复在哪里？同一层节点之间的「谁连谁」只取决于树结构；完美树每层是满的，下一层最左节点永远是当前层最左节点的 <code>left</code>，不必再用队列记层界。</p>
<p class="thinking-step">3. 关键观察：处理第 k 层时，第 k 层的 <code>next</code> 已经填好，可以把第 k 层当作<strong>链表</strong>，用 <code>curr = curr.next</code> 遍历，同时在遍历过程中把第 k+1 层的 <code>next</code> 连起来。</p>
<p class="thinking-step">4. 手推示例 1 第一层：<code>curr=1</code>，<code>1.left.next=2</code>，<code>1.right.next=3</code>（因 <code>1.next</code> 为空，右孩子无跨父兄弟）。第二层：<code>curr=2</code> 时 <code>4.next=5</code>；<code>curr=3</code> 时 <code>6.next=7</code>，且 <code>5.next=6</code> 来自 <code>2.right.next = 2.next.left</code>。</p>
<p class="thinking-step">5. 外层 <code>while leftmost.left</code>、内层 <code>while curr</code>，每个节点常数工作，时间 O(n)；除指针外无额外容器，空间 O(1)。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>root</code> 为空，直接返回</p>
<p class="code-step">2. <code>leftmost = root</code>；当 <code>leftmost.left</code> 存在（还有下一层）时循环</p>
<p class="code-step">3. <code>curr = leftmost</code>；内层沿 <code>curr.next</code> 走：先 <code>curr.left.next = curr.right</code></p>
<p class="code-step">4. 若 <code>curr.next != NULL</code>，令 <code>curr.right.next = curr.next.left</code>（跨父节点连右侧子树）</p>
<p class="code-step">5. <code>curr = curr.next</code>；内层结束后 <code>leftmost = leftmost.left</code>，进入下一层</p>
<p class="code-step">6. 返回 <code>root</code>（所有 <code>next</code> 已原地写好）</p>""",
        "code_python": """class Solution:
    def connect(self, root: \"Optional[Node]\") -> \"Optional[Node]\":
        if not root:
            return None
        leftmost = root
        while leftmost.left:          # 完美树：有左孩子 ⇔ 还有下一层
            curr = leftmost
            while curr:
                curr.left.next = curr.right
                if curr.next:
                    curr.right.next = curr.next.left
                curr = curr.next
            leftmost = leftmost.left
        return root""",
        "code_cpp": """class Solution {
public:
    Node* connect(Node* root) {
        if (!root) return nullptr;
        Node* leftmost = root;
        while (leftmost->left) {
            Node* curr = leftmost;
            while (curr) {
                curr->left->next = curr->right;
                if (curr->next)
                    curr->right->next = curr->next->left;
                curr = curr->next;
            }
            leftmost = leftmost->left;
        }
        return root;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 把 #117（非完美树）的写法直接搬来：本题保证每层满，可安全用 <code>leftmost.left</code> 下移；非完美树需 BFS 或更复杂的指针技巧。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 内层用 <code>left/right</code> 走下一层而不用 <code>next</code>：会破坏「O(1) 层序」思路，且与已填好的横向链不一致；应用 <code>curr = curr.next</code> 扫当前层。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记 <code>curr.next</code> 判空就写 <code>curr.right.next = curr.next.left</code>：层末节点的右孩子 <code>next</code> 必须保持 <code>NULL</code>。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空树</div>
    <code>root = [] → []</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单节点</div>
    <code>root = [1] → [1,#]</code>（无子层，<code>next</code> 仍为 NULL）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：两层完美树</div>
    <code>root = [1,2,3] → 1.next=2, 2.next=3, 3.next=NULL</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：官方示例 1</div>
    <code>root = [1,2,3,4,5,6,7] → 层 1: 1→2→3；层 2: 4→5→6→7</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：最深层仅一个节点（仍完美）</div>
    <code>高度 h 的完美树最左叶子 <code>next</code> 链应串满该层</code>
</div>""",
    },

    "populating-next-right-pointers-in-each-node-ii": {
        "type": "树层序BFS",
        "difficulty": "中等",
        "frontend_id": "117",
        "title": "填充每个节点的下一个右侧节点指针 II",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)（已建 next 链层序 + 常数哨兵；BFS 队列版 O(w)）",
        "description": """<p>给定一个<strong>普通二叉树</strong>（不要求满/完美），节点定义含 <code>val, left, right, next</code>。请填充每个 <code>next</code>，使其指向<strong>同一层</strong>的下一个右侧节点；若无右侧邻居则置 <code>NULL</code>。初始时所有 <code>next</code> 均为 <code>NULL</code>。</p>
<p><strong>进阶：</strong>只能使用常量级额外空间（递归栈不算额外空间）。</p>
<p>节点数 <code>[0, 6000]</code>，<code>-100 ≤ val ≤ 100</code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：root = [1,2,3,4,5,null,7]</div>
    <div class="example-output">输出：[1,#,2,3,#,4,5,7,#]</div>
    <div class="example-explain">第 2 层只有 2、3；第 3 层 4→5→7 横向串联，缺左子树的节点不参与该层 <code>next</code> 链。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：root = []</div>
    <div class="example-output">输出：[]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>leftmost</code></td><td>Node*</td><td><b>定义</b>：当前正在处理的<strong>层</strong>的最左节点，初始为 <code>root</code><br><b>维护</b>：处理完本层后，下一层链表已由 <code>dummy</code> 串好，最左节点即 <code>dummy.next</code><br><b>更新</b>：每层结束 <code>leftmost = dummy.next</code>；若为 <code>NULL</code> 则没有更深层</td></tr>
    <tr><td><code>curr</code></td><td>Node*</td><td><b>定义</b>：沿本层已填好的 <code>next</code> 从左到右行走的指针<br><b>维护</b>：每访问一个节点，把其存在的左/右孩子按层序追加到「下一层链表」<code>tail</code> 之后<br><b>更新</b>：<code>curr = curr.next</code>，直到本层扫完</td></tr>
    <tr><td><code>dummy</code> / <code>tail</code></td><td>Node*</td><td><b>定义</b>：<code>dummy</code> 是下一层链表的哨兵头；<code>tail</code> 指向已串好的最后一个孩子节点<br><b>维护</b>：每遇到 <code>curr.left</code> 或 <code>curr.right</code>，令 <code>tail.next = 该孩子</code> 并后移 <code>tail</code><br><b>更新</b>：进入新的一层前重置 <code>dummy = Node(0)</code>、<code>tail = dummy</code>（常数个哨兵，不占 O(n) 容器）</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力直觉：层序 BFS，队列按层收集节点，每层从左到右 <code>prev.next = node</code>——正确，但队列最坏 O(n) 额外空间，不满足进阶 O(1) 要求。</p>
<p class="thinking-step">2. 重复在哪里？#116 完美树能用 <code>leftmost.left</code> 直接跳到下一层最左，因为每层满且连续；本题子树可能缺失（如节点 3 只有右孩子 7），下一层最左<strong>不能</strong>简单用 <code>leftmost.left</code> 推断。</p>
<p class="thinking-step">3. 关键观察：处理第 k 层时，第 k 层的 <code>next</code> 已连成链表，可用 <code>curr = curr.next</code> 扫层；同时在扫的过程中，把第 k+1 层所有<strong>实际存在</strong>的孩子按从左到右顺序挂到一条新链表上。</p>
<p class="thinking-step">4. 手推示例 1 第 2 层：<code>curr=2</code> 时追加 4、5；<code>curr=3</code> 时追加 7，得到下一层链 4→5→7。第 3 层只有 4→5→7 三个节点，各自 <code>next</code> 在本层内连好即可。</p>
<p class="thinking-step">5. 外层 <code>while leftmost</code>、内层沿 <code>next</code> 扫层并用 <code>dummy/tail</code> 建下一层链，每个节点常数工作 O(n)；除常数哨兵外无队列，空间 O(1)。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>root</code> 为空，直接返回</p>
<p class="code-step">2. <code>leftmost = root</code>；当 <code>leftmost</code> 非空时处理一层</p>
<p class="code-step">3. 新建 <code>dummy</code> 哨兵与 <code>tail = dummy</code>，<code>curr = leftmost</code></p>
<p class="code-step">4. 内层沿 <code>curr.next</code>：若 <code>curr.left</code> 存在则挂到 <code>tail</code> 后；若 <code>curr.right</code> 存在同理；<code>curr = curr.next</code></p>
<p class="code-step">5. 本层扫完后 <code>leftmost = dummy.next</code>，进入下一层（可能为空链，循环结束）</p>
<p class="code-step">6. 返回 <code>root</code></p>""",
        "code_python": """class Solution:
    def connect(self, root: \"Optional[Node]\") -> \"Optional[Node]\":
        if not root:
            return None
        leftmost = root
        while leftmost:
            dummy = Node(0)
            tail = dummy
            curr = leftmost
            while curr:
                if curr.left:
                    tail.next = curr.left
                    tail = tail.next
                if curr.right:
                    tail.next = curr.right
                    tail = tail.next
                curr = curr.next
            leftmost = dummy.next
        return root""",
        "code_cpp": """class Solution {
public:
    Node* connect(Node* root) {
        if (!root) return nullptr;
        Node* leftmost = root;
        while (leftmost) {
            Node dummy(0);
            Node* tail = &dummy;
            Node* curr = leftmost;
            while (curr) {
                if (curr->left) {
                    tail->next = curr->left;
                    tail = tail->next;
                }
                if (curr->right) {
                    tail->next = curr->right;
                    tail = tail->next;
                }
                curr = curr->next;
            }
            leftmost = dummy.next;
        }
        return root;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 直接套用 #116 的 <code>curr.left.next = curr.right</code>：非完美树同一父节点的左右孩子可能只存在一个，且跨父连接需跳过缺失节点，必须用「下一层链表」逐个孩子追加。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 用 <code>leftmost.left</code> 找下一层起点：稀疏树下一层最左节点不一定是当前层最左的左孩子（例：最左节点只有右子树）。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 内层用 <code>left/right</code> 走当前层而非 <code>next</code>：会破坏 O(1) 层序思路；当前层应沿已填好的 <code>next</code> 横向扫描。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空树</div>
    <code>root = [] → []</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单节点</div>
    <code>root = [1] → [1,#]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：官方示例 1（稀疏层）</div>
    <code>root = [1,2,3,4,5,null,7] → 层 2: 2→3；层 3: 4→5→7</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：仅右链</div>
    <code>root = [1,null,2,null,3] → 每层只有一个节点，<code>next</code> 均为 NULL</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：某层只有一个孩子</div>
    <code>父节点只有 <code>right</code> 时，该孩子仍应正确接到同层 <code>next</code> 链末尾</code>
</div>""",
    },

    "pascals-triangle": {
        "type": "一维DP",
        "difficulty": "简单",
        "frontend_id": "118",
        "title": "杨辉三角",
        "time_complexity": "O(numRows²)",
        "space_complexity": "O(numRows²)（输出占主导；若只存上一行可 O(numRows)）",
        "description": """<p>给定一个非负整数 <code>numRows</code>，生成「杨辉三角」的前 <code>numRows</code> 行。</p>
<p>在<strong>「杨辉三角」</strong>中，每个数是它<strong>左上方</strong>和<strong>右上方</strong>的数的和；每行首尾元素均为 1。</p>
<p><code>1 ≤ numRows ≤ 30</code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：numRows = 5</div>
    <div class="example-output">输出：[[1],[1,1],[1,2,1],[1,3,3,1],[1,4,6,4,1]]</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：numRows = 1</div>
    <div class="example-output">输出：[[1]]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>triangle</code></td><td>list[list[int]]</td><td><b>定义</b>：已生成的杨辉三角，<code>triangle[r]</code> 为第 <code>r</code> 行（0 起）<br><b>维护</b>：每轮外层循环结束，<code>triangle</code> 多一行且该行满足递推关系<br><b>更新</b>：构造完 <code>row</code> 后 <code>triangle.append(row)</code></td></tr>
    <tr><td><code>row</code></td><td>list[int]</td><td><b>定义</b>：当前正在构造的第 <code>r</code> 行，长度为 <code>r+1</code><br><b>维护</b>：<code>row[0]</code> 与 <code>row[r]</code> 恒为 1；中间位由上一行相邻两数相加<br><b>更新</b>：每新一层重置为 <code>[1]</code>，再逐位填中间，最后补末尾 <code>1</code>（或先定两端再填中间）</td></tr>
    <tr><td><code>prev</code></td><td>list[int]</td><td><b>定义</b>：上一行 <code>triangle[r-1]</code>，长度 <code>r</code><br><b>维护</b>：仅在本层构造中间元素时使用<br><b>更新</b>：每轮 <code>prev = triangle[-1]</code>（或直接用 <code>triangle[r-1]</code>）</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力直觉：按定义对每个位置递归求「左上方 + 右上方」，边界返回 1——正确但大量重复计算，复杂度指数级。</p>
<p class="thinking-step">2. 重复在哪里？第 <code>r</code> 行的每个数只依赖第 <code>r-1</code> 行<strong>相邻两个</strong>数，同一上一行元素被多次相加，应按行自底向上填表，不要对每个格子单独递归。</p>
<p class="thinking-step">3. 递推：第 0 行 <code>[1]</code>；第 <code>r</code> 行（<code>r≥1</code>）长度为 <code>r+1</code>，<code>row[0]=row[r]=1</code>，且 <code>row[j] = prev[j-1] + prev[j]</code>（<code>1≤j≤r-1</code>）。手推 <code>numRows=5</code> 可得官方输出。</p>
<p class="thinking-step">4. 外层循环行号、内层填中间位即可；共 <code>1+2+…+numRows</code> 个元素，时间 O(numRows²)，空间主要由输出矩阵决定。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>numRows == 0</code>（本题约束下不会出现）返回空；否则初始化 <code>triangle = [[1]]</code></p>
<p class="code-step">2. 对 <code>r = 1 .. numRows-1</code> 构造新行：<code>row = [1]</code></p>
<p class="code-step">3. 令 <code>prev = triangle[r-1]</code>，对 <code>j = 1 .. r-1</code> 执行 <code>row.append(prev[j-1] + prev[j])</code></p>
<p class="code-step">4. 行末再 <code>row.append(1)</code>，将 <code>row</code> 加入 <code>triangle</code></p>
<p class="code-step">5. 返回 <code>triangle</code></p>""",
        "code_python": """class Solution:
    def generate(self, numRows: int) -> list[list[int]]:
        if numRows == 0:
            return []
        triangle = [[1]]
        for r in range(1, numRows):
            prev = triangle[r - 1]
            row = [1]
            for j in range(1, r):
                row.append(prev[j - 1] + prev[j])
            row.append(1)
            triangle.append(row)
        return triangle""",
        "code_cpp": """class Solution {
public:
    vector<vector<int>> generate(int numRows) {
        vector<vector<int>> triangle;
        if (numRows == 0) return triangle;
        triangle.push_back({1});
        for (int r = 1; r < numRows; ++r) {
            const vector<int>& prev = triangle[r - 1];
            vector<int> row = {1};
            for (int j = 1; j < r; ++j)
                row.push_back(prev[j - 1] + prev[j]);
            row.push_back(1);
            triangle.push_back(move(row));
        }
        return triangle;
    }
};
// 时间 O(numRows²)，空间 O(numRows²)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 内层下标越界：中间位只用 <code>j ∈ [1, r-1]</code>，对应 <code>prev[j-1]+prev[j]</code>；若写成 <code>j ∈ [0, r)</code> 会在 <code>j=0</code> 访问 <code>prev[-1]</code> 语义错误或越界。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记每行两端为 1：只递推中间会把首尾当成 0 或漏填，输出行长度不对。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 行数 off-by-one：应生成恰好 <code>numRows</code> 行（第 0 行算一行）；循环 <code>r &lt; numRows</code> 且已有首行，或 <code>range(numRows)</code> 内区分首行，避免多一行或少一行。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：一行</div>
    <code>numRows = 1 → [[1]]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：两行</div>
    <code>numRows = 2 → [[1],[1,1]]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：官方示例 1</div>
    <code>numRows = 5 → 第五行 [1,4,6,4,1]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：最大规模</div>
    <code>numRows = 30 → 第 30 行 30 个元素，中间位由第 29 行递推，无溢出（值在 int 范围内）</code>
</div>""",
    },

    "pascals-triangle-ii": {
        "type": "一维DP",
        "difficulty": "简单",
        "frontend_id": "119",
        "title": "杨辉三角 II",
        "time_complexity": "O(rowIndex²)",
        "space_complexity": "O(rowIndex)（只存当前一行；输出长度 rowIndex+1）",
        "description": """<p>给定一个非负索引 <code>rowIndex</code>，返回「杨辉三角」的第 <code>rowIndex</code> 行。</p>
<p>在<strong>「杨辉三角」</strong>中，每个数是它<strong>左上方</strong>和<strong>右上方</strong>的数的和；每行首尾元素均为 1。</p>
<p><code>0 ≤ rowIndex ≤ 33</code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：rowIndex = 3</div>
    <div class="example-output">输出：[1,3,3,1]</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：rowIndex = 0</div>
    <div class="example-output">输出：[1]</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：rowIndex = 1</div>
    <div class="example-output">输出：[1,1]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>row</code></td><td>list[int]</td><td><b>定义</b>：当前已构造到第 <code>r</code> 行的杨辉行，长度 <code>r+1</code>，且满足递推关系<br><b>维护</b>：每轮外层循环结束，<code>row</code> 表示多了一行后的正确结果；首尾恒为 1<br><b>更新</b>：由上一长度的 <code>row</code> 原地递推中间位并 <code>append(1)</code>，或每轮重建新行</td></tr>
    <tr><td><code>r</code></td><td>int</td><td><b>定义</b>：外层循环变量，表示正在从第 <code>r-1</code> 行推到第 <code>r</code> 行<br><b>维护</b>：<code>r</code> 从 1 递增到 <code>rowIndex</code><br><b>更新</b>：每轮 <code>r += 1</code>，直到 <code>row</code> 即为第 <code>rowIndex</code> 行</td></tr>
    <tr><td><code>j</code></td><td>int</td><td><b>定义</b>：内层下标，用于更新第 <code>r</code> 行的中间元素<br><b>维护</b>：原地法时 <strong>从右向左</strong> 遍历，避免覆盖尚未使用的旧 <code>row[j-1]</code><br><b>更新</b>：<code>row[j] = row[j] + row[j-1]</code>（<code>j</code> 从 <code>r-1</code> 降到 1）</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：像 #118 一样从第 0 行一直生成到第 <code>rowIndex</code> 行，存整个三角或只留最后一行——正确，但若每层开新数组会多占空间。</p>
<p class="thinking-step">2. 重复在哪里？我们只需要<strong>最后一行</strong>，每一层的新行只依赖上一层相邻两数；上一层数据在算完当前层中间位后，旧左邻值会被覆盖，所以<strong>从左往右</strong>原地加会破坏尚未使用的 <code>row[j-1]</code>。</p>
<p class="thinking-step">3. 优化：用<strong>一个</strong>数组 <code>row</code> 表示「当前行」，每向下一层：先从右到左做 <code>row[j] += row[j-1]</code>，再在末尾补 1；循环 <code>rowIndex</code> 次即得目标行。手推 <code>rowIndex=3</code>：<code>[1]→[1,1]→[1,2,1]→[1,3,3,1]</code>。</p>
<p class="thinking-step">4. 共约 <code>1+2+…+rowIndex</code> 次更新，时间 O(rowIndex²)；除输出外只保留一行，空间 O(rowIndex)。</p>""",
        "code_steps": """<p class="code-step">1. 初始化 <code>row = [1]</code>（第 0 行）</p>
<p class="code-step">2. 若 <code>rowIndex == 0</code> 直接返回 <code>row</code></p>
<p class="code-step">3. 对 <code>r = 1 .. rowIndex</code>：内层 <code>j</code> 从 <code>r-1</code> 递减到 1，执行 <code>row[j] = row[j] + row[j-1]</code></p>
<p class="code-step">4. 每层结束 <code>row.append(1)</code> 作为新行末尾的 1</p>
<p class="code-step">5. 返回 <code>row</code>（长度 <code>rowIndex+1</code>）</p>""",
        "code_python": """class Solution:
    def getRow(self, rowIndex: int) -> list[int]:
        row = [1]
        for r in range(1, rowIndex + 1):
            for j in range(r - 1, 0, -1):
                row[j] = row[j] + row[j - 1]
            row.append(1)
        return row""",
        "code_cpp": """class Solution {
public:
    vector<int> getRow(int rowIndex) {
        vector<int> row = {1};
        for (int r = 1; r <= rowIndex; ++r) {
            for (int j = r - 1; j >= 1; --j)
                row[j] = row[j] + row[j - 1];
            row.push_back(1);
        }
        return row;
    }
};
// 时间 O(rowIndex²)，额外空间 O(rowIndex)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 原地更新方向错误：从左到右做 <code>row[j]+=row[j-1]</code> 会先把左边的旧值改掉，后面位置算错；必须<strong>从右向左</strong>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记每层末尾补 1：只更新中间位会导致行长度仍为 <code>r</code> 而非 <code>r+1</code>，输出缺最后一个 1。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 循环上界 off-by-one：应执行 <code>rowIndex</code> 次「向下一层」递推（<code>r</code> 从 1 到 <code>rowIndex</code>）；若只循环到 <code>rowIndex-1</code> 会少一行。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：第 0 行</div>
    <code>rowIndex = 0 → [1]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：第 1 行</div>
    <code>rowIndex = 1 → [1,1]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：官方示例 1</div>
    <code>rowIndex = 3 → [1,3,3,1]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：最大索引</div>
    <code>rowIndex = 33 → 34 个元素，中间组合数仍在 32 位 int 范围内</code>
</div>""",
    },

    "triangle": {
        "type": "二维DP",
        "difficulty": "中等",
        "frontend_id": "120",
        "title": "三角形最小路径和",
        "time_complexity": "O(n²)（n 为三角形行数）",
        "space_complexity": "O(1)（自底向上原地修改 triangle）",
        "description": """<p>给定一个三角形 <code>triangle</code>，找出自顶向下的最小路径和。</p>
<p>每一步只能移动到下一行中<strong>相邻</strong>的结点上：若当前位于下标 <code>i</code>，下一步可到下标 <code>i</code> 或 <code>i + 1</code>。</p>
<p><code>1 ≤ triangle.length ≤ 200</code>，第 <code>i</code> 行有 <code>i+1</code> 个数，元素范围 <code>[-10⁴, 10⁴]</code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：triangle = [[2],[3,4],[6,5,7],[4,1,8,3]]</div>
    <div class="example-output">输出：11</div>
    <div class="example-explain">路径 2→3→5→1，和为 11。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：triangle = [[-10]]</div>
    <div class="example-output">输出：-10</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>triangle[i][j]</code>（原地）</td><td>int</td><td><b>定义</b>：自底向上处理后，表示从 <code>(i,j)</code> 出发到三角形<strong>底部</strong>的最小路径和（含当前格数值）<br><b>维护</b>：处理完第 <code>i</code> 行后，该行每个位置已是「往下走最优」的累计和<br><b>更新</b>：<code>triangle[i][j] += min(triangle[i+1][j], triangle[i+1][j+1])</code>，从倒数第二行向上逐行填</td></tr>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：当前正在「压缩」的行号，自底向上<br><b>维护</b>：<code>i</code> 从 <code>n-2</code> 递减到 0，最后一行无需更新<br><b>更新</b>：每轮处理完一行所有 <code>j</code> 后 <code>i -= 1</code></td></tr>
    <tr><td><code>j</code></td><td>int</td><td><b>定义</b>：第 <code>i</code> 行上的列下标，范围 <code>0 .. i</code><br><b>维护</b>：同一行内各 <code>j</code> 的更新只读<strong>下一行</strong> <code>i+1</code> 的两个邻居，互不覆盖<br><b>更新</b>：从左到右或任意顺序遍历 <code>j</code> 均可（因为只依赖尚未改动的 <code>i+1</code> 行）</td></tr>
    <tr><td><code>dp[i][j]</code>（显式表）</td><td>int[][]</td><td><b>定义</b>：从 <code>(i,j)</code> 到最底行的最小路径和（不修改输入时的等价语义）<br><b>维护</b>：<code>dp[n-1][j] = triangle[n-1][j]</code>；向上递推取两子 min<br><b>更新</b>：答案为 <code>dp[0][0]</code>；可压成一行 <code>O(n)</code> 额外空间</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：从顶点 DFS，每步向左下或右下，到底部累加路径和，取全局最小——正确，但分支约 <code>2^(n-1)</code>，<code>n≤200</code> 必超时。</p>
<p class="thinking-step">2. 重复在哪里？子问题「从 <code>(i,j)</code> 往下走的最小和」只依赖下一行的 <code>(i+1,j)</code> 与 <code>(i+1,j+1)</code>，同一格会被多条上层路径重复计算——典型 DP。</p>
<p class="thinking-step">3. 自顶向下：<code>f(i,j) = triangle[i][j] + min(f(i+1,j), f(i+1,j+1))</code>，记忆化或表格；自<strong>底</strong>向上等价且更自然：最后一行已是答案片段，往上每层把「选哪条腿更便宜」加进当前格。</p>
<p class="thinking-step">4. 手推示例 1 最底行不动；倒数第二行 <code>[4,1,8,3]</code> 上一行 <code>[6,5,7]</code>：<code>6+=min(4,1)=7</code>，<code>5+=min(1,8)=6</code>，<code>7+=min(8,3)=10</code>；再往上得顶 <code>2+min(9,10)=11</code>。</p>
<p class="thinking-step">5. 允许改输入时直接在 <code>triangle</code> 上原地 DP，额外空间 O(1)；否则另开 <code>O(n)</code> 的一行滚动数组。</p>""",
        "code_steps": """<p class="code-step">1. 取 <code>n = len(triangle)</code>；若 <code>n == 1</code> 直接返回 <code>triangle[0][0]</code></p>
<p class="code-step">2. 从 <code>i = n-2</code>  downto 0 遍历每一行</p>
<p class="code-step">3. 对每个 <code>j in range(i+1)</code>：<code>triangle[i][j] += min(triangle[i+1][j], triangle[i+1][j+1])</code></p>
<p class="code-step">4. 全部行处理完后，顶点的值即为自顶向下最小路径和</p>
<p class="code-step">5. 返回 <code>triangle[0][0]</code></p>""",
        "code_python": """class Solution:
    def minimumTotal(self, triangle: list[list[int]]) -> int:
        n = len(triangle)
        for i in range(n - 2, -1, -1):
            for j in range(i + 1):
                triangle[i][j] += min(triangle[i + 1][j], triangle[i + 1][j + 1])
        return triangle[0][0]""",
        "code_cpp": """class Solution {
public:
    int minimumTotal(vector<vector<int>>& triangle) {
        int n = triangle.size();
        for (int i = n - 2; i >= 0; --i)
            for (int j = 0; j <= i; ++j)
                triangle[i][j] += min(triangle[i + 1][j], triangle[i + 1][j + 1]);
        return triangle[0][0];
    }
};
// 时间 O(n²)，额外空间 O(1)（原地）""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 递推方向反了：自顶向下需要尚未算出的 <code>f(i+1,*)</code>，易写错边界；自底向上时最后一行不要参与内层 min，循环应从 <code>n-2</code> 开始。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 下标混淆：第 <code>i</code> 行只有 <code>i+1</code> 个元素，内层 <code>j</code> 上界是 <code>i</code>（含），访问下一行时用 <code>j</code> 与 <code>j+1</code>，不能当成矩形网格的 <code>dp[i][j-1]</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 与 #64 最小路径和混用递推：本题是三角形两岔 min，不是矩形「上/左」；负数路径和仍用 min，不要误用 max 或绝对值。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单行</div>
    <code>[[-10]] → -10</code>（无向下步，循环不执行）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：两行</div>
    <code>[[1],[2,3]] → 3</code>（1+2 与 1+3 取 min）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：官方示例 1</div>
    <code>四层三角 → 11</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：全负</div>
    <code>[[-1],[-2,-3]] → -4</code>（路径和可为负，仍求 min）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：大 n</div>
    <code>n=200</code> 时约 2×10⁴ 次更新，注意 Python 原地修改是否允许（LeetCode 允许改 triangle）</div>""",
    },

    "two-sum": {
        "type": "哈希表",
        "difficulty": "简单",
        "frontend_id": "1",
        "title": "两数之和",
        "time_complexity": "O(n)",
        "space_complexity": "O(n)",
        "description": """<p>给定一个整数数组 <code>nums</code> 和一个整数目标值 <code>target</code>，请你在该数组中找出<b>和为目标值</b> <code>target</code> 的那<b>两个</b>整数，并返回它们的数组下标。你可以假设每种输入只会对应一个答案，且同一个元素不能使用两遍。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [2,7,11,15], target = 9</div>
    <div class="example-output">输出：[0,1]（因为 nums[0] + nums[1] == 9）</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [3,2,4], target = 6</div>
    <div class="example-output">输出：[1,2]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>seen</code></td><td>map&lt;int,int&gt;</td><td><b>定义</b>：已扫描过的「值 → 下标」映射<br><b>维护</b>：每轮结束后，seen 里存着 nums[0..i] 每个值最后出现的下标<br><b>更新</b>：处理完 nums[i] 后 seen[nums[i]] = i</td></tr>
    <tr><td><code>target - x</code></td><td>int</td><td><b>定义</b>：当前元素 x 需要的「另一半」<br><b>维护</b>：随 x 变化<br><b>更新</b>：每轮用它去 seen 里查是否出现过</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：双重循环枚举所有 (i, j) 看和是否为 target，O(n²)。</p>
<p class="thinking-step">2. 重复在哪？对每个 x 都在「重新遍历」找 target - x，其实只要知道它之前是否出现过。</p>
<p class="thinking-step">3. 把「找另一半」变成查表：用哈希表存已扫过的值到下标，查找变 O(1)。</p>
<p class="thinking-step">4. 边扫边存：先查 target - x 是否在表里，再把 x 存入，保证不会用到自己。</p>""",
        "code_steps": """<p class="code-step">1. 初始化空哈希表 <code>seen</code></p>
<p class="code-step">2. 遍历数组，对每个 <code>x = nums[i]</code>：先查 <code>target - x</code> 是否在 seen 中</p>
<p class="code-step">3. 若在，返回 <code>[seen[target-x], i]</code></p>
<p class="code-step">4. 否则把 <code>seen[x] = i</code> 记入历史</p>""",
        "code_python": """class Solution:
    def twoSum(self, nums: list[int], target: int) -> list[int]:
        seen = {}  # 值 -> 下标
        for i, x in enumerate(nums):
            if target - x in seen:
                return [seen[target - x], i]
            seen[x] = i
        return []""",
        "code_cpp": """class Solution {
public:
    vector<int> twoSum(vector<int>& nums, int target) {
        unordered_map<int, int> seen;  // 值 -> 下标
        for (int i = 0; i < nums.size(); i++) {
            auto it = seen.find(target - nums[i]);
            if (it != seen.end()) return {it->second, i};
            seen[nums[i]] = i;
        }
        return {};
    }
};
// 时间 O(n)，空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 必须「先查后存」：如果先把 x 存进表再查，可能会把自己当成另一半（当 target = 2*x 时）。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 返回的是下标不是值；题目保证恰有一个答案，无需继续遍历。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 有重复值时哈希表会覆盖旧下标，但因为答案唯一，不影响正确性。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：包含负数</div>
    <code>nums = [-3,4,3,90], target = 0 → [0,2]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：两个相同值</div>
    <code>nums = [3,3], target = 6 → [0,1]</code>
</div>""",
    },

    "two-sum-ii-input-array-is-sorted": {
        "type": "双指针",
        "difficulty": "中等",
        "frontend_id": "167",
        "title": "两数之和 II - 输入有序数组",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>给你一个下标从 <strong>1</strong> 开始的整数数组 <code>numbers</code>，该数组已按<strong>非递减顺序</strong>排列。</p>
<p>请你从数组中找出满足相加之和等于目标数 <code>target</code> 的<strong>两个</strong>数，分别记为 <code>numbers[index<sub>1</sub>]</code> 与 <code>numbers[index<sub>2</sub>]</code>，其中 <code>1 &lt;= index<sub>1</sub> &lt; index<sub>2</sub> &lt;= numbers.length</code>。</p>
<p>以长度为 2 的整数数组 <code>[index<sub>1</sub>, index<sub>2</sub>]</code> 的形式返回这两个下标。可以假设每个输入<strong>只对应唯一的答案</strong>，且<strong>不可以</strong>重复使用同一元素；要求只使用常数级额外空间。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：numbers = [2,7,11,15], target = 9</div>
    <div class="example-output">输出：[1,2]</div>
    <div class="example-explain">2 与 7 之和为 9，下标 1 与 2（题目为 1 基下标）。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：numbers = [2,3,4], target = 6</div>
    <div class="example-output">输出：[1,3]</div>
    <div class="example-explain">2 与 4 之和为 6。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：numbers = [-1,0], target = -1</div>
    <div class="example-output">输出：[1,2]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>l, r</code></td><td>int</td><td><b>定义</b>：当前候选数对的左右下标（0 基），保证 <code>l &lt; r</code><br><b>维护</b>：初始 <code>l=0, r=n-1</code>，覆盖最小值与最大值的配对，再逐对缩小搜索范围<br><b>更新</b>：若 <code>numbers[l]+numbers[r] &lt; target</code> 则 <code>l++</code>（需要更大和）；若更大则 <code>r--</code>；相等则找到答案</td></tr>
    <tr><td><code>sum</code></td><td>int</td><td><b>定义</b>：当前两指针所指元素之和<br><b>维护</b>：每轮由 <code>numbers[l]</code> 与 <code>numbers[r]</code> 即时算出<br><b>更新</b>：<code>sum = numbers[l] + numbers[r]</code>，据此决定移动哪一侧指针</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 与 #1 两数之和类似，但数组有序且要返回<strong>1 基下标</strong>。暴力双重循环 O(n²)，<code>n=3×10⁴</code> 偏紧。</p>
<p class="thinking-step">2. 若仍用哈希表，O(n) 可行，但题面要求<strong>常数空间</strong>——有序性还没用上。</p>
<p class="thinking-step">3. 固定较小值 <code>numbers[l]</code> 时，较大值应在右侧；若把 <code>r</code> 左移，和只会更小。所以有序数组上「找配对」适合双指针：一头最小、一头最大。</p>
<p class="thinking-step">4. 若当前和 &lt; target，说明配对太小，只能让左指针右移（换更大的左端）；若和 &gt; target，只能右指针左移。每步至少排除一个下标，共 O(n) 次。</p>
<p class="thinking-step">5. 唯一答案保证找到即停；返回时把 0 基下标 <code>+1</code> 即可。</p>""",
        "code_steps": """<p class="code-step">1. <code>l = 0</code>，<code>r = len(numbers) - 1</code></p>
<p class="code-step">2. 当 <code>l &lt; r</code>：计算 <code>s = numbers[l] + numbers[r]</code></p>
<p class="code-step">3. 若 <code>s == target</code>，返回 <code>[l + 1, r + 1]</code>（转为 1 基下标）</p>
<p class="code-step">4. 若 <code>s &lt; target</code>，<code>l++</code>；否则 <code>r--</code></p>
<p class="code-step">5. 题目保证有解，循环内必返回</p>""",
        "code_python": """class Solution:
    def twoSum(self, numbers: list[int], target: int) -> list[int]:
        l, r = 0, len(numbers) - 1
        while l < r:
            s = numbers[l] + numbers[r]
            if s == target:
                return [l + 1, r + 1]  # 题目要求 1 基下标
            if s < target:
                l += 1
            else:
                r -= 1
        return []""",
        "code_cpp": """class Solution {
public:
    vector<int> twoSum(vector<int>& numbers, int target) {
        int l = 0, r = (int)numbers.size() - 1;
        while (l < r) {
            long long s = (long long)numbers[l] + numbers[r];
            if (s == target)
                return {l + 1, r + 1};  // 1 基下标
            if (s < target)
                l++;
            else
                r--;
        }
        return {};
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 返回的是<strong>1 基下标</strong> <code>[index1, index2]</code>，不是 0 基，也不要返回值本身。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 和与 <code>target</code> 比较时建议用 <code>long long</code>（C++）或注意溢出：两数可达 ±1000，和仍在 int 内，但养成习惯更稳。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> <code>s &lt; target</code> 时只能 <code>l++</code>；<code>s &gt; target</code> 时只能 <code>r--</code>。搞反会漏解或死循环。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：含负数</div>
    <code>numbers = [-1, 0], target = -1 → [1, 2]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：最短长度</div>
    <code>numbers = [1, 2], target = 3 → [1, 2]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：答案在两端</div>
    <code>numbers = [1, 2, 3, 4, 4, 9, 56, 90], target = 91 → [7, 8]</code>（最小与最大元配成 target）
</div>""",
    },

    "add-two-numbers": {
        "type": "链表指针",
        "difficulty": "中等",
        "frontend_id": "2",
        "title": "两数相加",
        "time_complexity": "O(max(m,n))",
        "space_complexity": "O(max(m,n))",
        "description": """<p>给你两个<b>非空</b>的链表，表示两个非负整数。它们每位数字都是按照<b>逆序</b>的方式存储的，并且每个节点只能存储一位数字。请你将两个数相加，并以相同形式返回一个表示和的链表。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：l1 = [2,4,3], l2 = [5,6,4]（即 342 + 465）</div>
    <div class="example-output">输出：[7,0,8]（即 807）</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>dummy</code></td><td>ListNode*</td><td><b>定义</b>：哑结点，其 next 永远指向结果链表真正的头<br><b>维护</b>：不变，最后返回 dummy.next<br><b>更新</b>：不更新</td></tr>
    <tr><td><code>cur</code></td><td>ListNode*</td><td><b>定义</b>：结果链表的尾指针<br><b>维护</b>：始终指向已建好部分的最后一个节点<br><b>更新</b>：每接一个新节点后 cur = cur.next</td></tr>
    <tr><td><code>carry</code></td><td>int</td><td><b>定义</b>：进位（0 或 1）<br><b>维护</b>：等于上一位相加结果整除 10<br><b>更新</b>：carry = 当前位和 // 10</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 逆序存储正好模拟竖式加法：从个位开始逐位相加。</p>
<p class="thinking-step">2. 每位的和 = l1 当前位 + l2 当前位 + 进位；结果位是和对 10 取余，新进位是和整除 10。</p>
<p class="thinking-step">3. 用哑结点简化头节点的处理，避免单独判断第一个节点。</p>
<p class="thinking-step">4. 循环条件要包含 carry：两链表都走完但还有进位时（如 5+5）也要再建一个节点。</p>""",
        "code_steps": """<p class="code-step">1. 建哑结点 <code>dummy</code>，<code>cur = dummy</code>，<code>carry = 0</code></p>
<p class="code-step">2. 当 <code>l1</code> 或 <code>l2</code> 或 <code>carry</code> 非空时循环</p>
<p class="code-step">3. 求和 <code>s = carry + (l1?) + (l2?)</code>，同时后移 l1/l2</p>
<p class="code-step">4. <code>carry, digit = divmod(s, 10)</code>，新建节点接到 cur 后，cur 前移</p>
<p class="code-step">5. 返回 <code>dummy.next</code></p>""",
        "code_python": """# class ListNode:
#     def __init__(self, val=0, next=None):
#         self.val = val
#         self.next = next

class Solution:
    def addTwoNumbers(self, l1: ListNode, l2: ListNode) -> ListNode:
        dummy = ListNode()   # 哑结点，dummy.next 是结果头
        cur = dummy          # 结果链表尾指针
        carry = 0            # 进位
        while l1 or l2 or carry:
            s = carry
            if l1:
                s += l1.val
                l1 = l1.next
            if l2:
                s += l2.val
                l2 = l2.next
            carry, digit = divmod(s, 10)
            cur.next = ListNode(digit)
            cur = cur.next
        return dummy.next""",
        "code_cpp": """class Solution {
public:
    ListNode* addTwoNumbers(ListNode* l1, ListNode* l2) {
        ListNode dummy;          // 哑结点
        ListNode* cur = &dummy;  // 结果链表尾指针
        int carry = 0;           // 进位
        while (l1 || l2 || carry) {
            int s = carry;
            if (l1) { s += l1->val; l1 = l1->next; }
            if (l2) { s += l2->val; l2 = l2->next; }
            carry = s / 10;
            cur->next = new ListNode(s % 10);
            cur = cur->next;
        }
        return dummy.next;
    }
};
// 时间 O(max(m,n))，空间 O(max(m,n))""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 循环条件别忘了 <code>carry</code>：最高位相加产生进位时还要补一个节点。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 两链表长度可能不同，取值前要判空。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 用哑结点避免「结果头节点」的特殊处理，最后返回 dummy.next 而不是 dummy。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：进位到新位</div>
    <code>l1 = [5], l2 = [5] → [0,1]（5+5=10）</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：长度不等</div>
    <code>l1 = [9,9,9], l2 = [1] → [0,0,0,1]</code>
</div>""",
    },

    "longest-substring-without-repeating-characters": {
        "type": "可变滑窗",
        "difficulty": "中等",
        "frontend_id": "3",
        "title": "无重复字符的最长子串",
        "time_complexity": "O(n)",
        "space_complexity": "O(|Σ|)",
        "description": """<p>给定一个字符串 <code>s</code>，请你找出其中不含有重复字符的<b>最长子串</b>的长度。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：s = "abcabcbb"</div>
    <div class="example-output">输出：3（最长子串是 "abc"）</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：s = "pwwkew"</div>
    <div class="example-output">输出：3（最长子串是 "wke"）</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>left</code></td><td>int</td><td><b>定义</b>：当前无重复窗口的左边界<br><b>维护</b>：窗口 [left, right] 内永远无重复字符<br><b>更新</b>：遇到重复字符时，跳到该字符上次出现位置的右侧</td></tr>
    <tr><td><code>last[c]</code></td><td>map&lt;char,int&gt;</td><td><b>定义</b>：字符 c 最近一次出现的下标<br><b>维护</b>：随扫描实时更新<br><b>更新</b>：每轮 last[s[right]] = right</td></tr>
    <tr><td><code>ans</code></td><td>int</td><td><b>定义</b>：无重复子串的最大长度<br><b>维护</b>：所有合法窗口长度的最大值<br><b>更新</b>：ans = max(ans, right - left + 1)</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：枚举所有子串再判断是否有重复，O(n³) 或 O(n²)。</p>
<p class="thinking-step">2. 重复在哪？right 右移时，其实只有「新加入的字符」可能造成重复。</p>
<p class="thinking-step">3. 用滑动窗口：right 不断右扩，一旦 s[right] 在窗口内出现过，就把 left 跳过去。</p>
<p class="thinking-step">4. 关键：记录每个字符最近的下标，跳 left 时只能往右（用 max/判断 last[c] >= left），不能倒退。</p>""",
        "code_steps": """<p class="code-step">1. <code>last = {}</code>，<code>left = 0</code>，<code>ans = 0</code></p>
<p class="code-step">2. 遍历 <code>right</code>：若 <code>s[right]</code> 在 last 中且 <code>last[c] >= left</code>，则 <code>left = last[c] + 1</code></p>
<p class="code-step">3. 更新 <code>last[s[right]] = right</code></p>
<p class="code-step">4. <code>ans = max(ans, right - left + 1)</code></p>""",
        "code_python": """class Solution:
    def lengthOfLongestSubstring(self, s: str) -> int:
        last = {}   # 字符 -> 最近一次出现的下标
        left = 0    # 当前窗口左边界
        ans = 0
        for right, c in enumerate(s):
            if c in last and last[c] >= left:
                left = last[c] + 1   # 左边界跳到重复字符右侧
            last[c] = right
            ans = max(ans, right - left + 1)
        return ans""",
        "code_cpp": """class Solution {
public:
    int lengthOfLongestSubstring(string s) {
        unordered_map<char, int> last;  // 字符 -> 最近下标
        int left = 0, ans = 0;
        for (int right = 0; right < (int)s.size(); right++) {
            char c = s[right];
            auto it = last.find(c);
            if (it != last.end() && it->second >= left)
                left = it->second + 1;
            last[c] = right;
            ans = max(ans, right - left + 1);
        }
        return ans;
    }
};
// 时间 O(n)，空间 O(|Σ|)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 跳 left 前必须判断 <code>last[c] >= left</code>：字符虽出现过但若在窗口左侧之外，不能把 left 往回拉。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 先跳 left 再更新 last[c]，顺序不能反。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 窗口长度是 <code>right - left + 1</code>，不要漏掉 +1。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空串</div>
    <code>s = "" → 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：全相同</div>
    <code>s = "bbbb" → 1</code>
</div>""",
    },

    "median-of-two-sorted-arrays": {
        "type": "二分查找",
        "difficulty": "困难",
        "frontend_id": "4",
        "title": "寻找两个正序数组的中位数",
        "time_complexity": "O(log(min(m,n)))",
        "space_complexity": "O(1)",
        "description": """<p>给定两个大小分别为 <code>m</code> 和 <code>n</code> 的正序（从小到大）数组 <code>nums1</code> 和 <code>nums2</code>，请你找出并返回这两个正序数组的<b>中位数</b>。要求算法的时间复杂度为 O(log(m+n))。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums1 = [1,3], nums2 = [2]</div>
    <div class="example-output">输出：2.0（合并后 [1,2,3]，中位数 2）</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums1 = [1,2], nums2 = [3,4]</div>
    <div class="example-output">输出：2.5（合并后 [1,2,3,4]，中位数 (2+3)/2）</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：较短数组 nums1 划入「左半部分」的元素个数<br><b>维护</b>：二分范围 [0, m]<br><b>更新</b>：切分不合法时 i 左移或右移</td></tr>
    <tr><td><code>j</code></td><td>int</td><td><b>定义</b>：nums2 划入左半部分的个数，由 i 决定<br><b>维护</b>：始终满足 i + j = 左半部分总数<br><b>更新</b>：j = total_left - i</td></tr>
    <tr><td><code>L1,R1,L2,R2</code></td><td>int</td><td><b>定义</b>：两数组在切分处的左/右边界值（越界用 ±∞）<br><b>维护</b>：合法切分需 L1&le;R2 且 L2&le;R1<br><b>更新</b>：随 i,j 取值</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：合并两数组再取中位数，O(m+n)，但题目要 O(log)。</p>
<p class="thinking-step">2. 中位数的本质：把两数组切成「左右两半」，左半所有数 &le; 右半所有数，且左半元素个数固定。</p>
<p class="thinking-step">3. 只要确定 nums1 在哪切（切 i 个），nums2 的切法 j 就唯一确定（i + j = 左半总数）。</p>
<p class="thinking-step">4. 对较短数组二分 i：若 L1 &gt; R2 说明 i 太大，左移；若 L2 &gt; R1 说明 i 太小，右移。</p>""",
        "code_steps": """<p class="code-step">1. 保证在较短数组上二分（必要时交换）</p>
<p class="code-step">2. <code>total_left = (m + n + 1) // 2</code>，二分 <code>i</code> 于 [0, m]</p>
<p class="code-step">3. <code>j = total_left - i</code>，取四个边界 L1/R1/L2/R2（越界用 ±∞）</p>
<p class="code-step">4. 若 <code>L1 &le; R2 且 L2 &le; R1</code>：奇数返回 max(L1,L2)，偶数返回 (max(L1,L2)+min(R1,R2))/2</p>
<p class="code-step">5. 否则据 <code>L1 &gt; R2</code> 调整二分区间</p>""",
        "code_python": """class Solution:
    def findMedianSortedArrays(self, nums1: list[int], nums2: list[int]) -> float:
        if len(nums1) > len(nums2):      # 保证在较短数组上二分
            nums1, nums2 = nums2, nums1
        m, n = len(nums1), len(nums2)
        total_left = (m + n + 1) // 2
        INF = float('inf')
        lo, hi = 0, m
        while lo <= hi:
            i = (lo + hi) // 2           # nums1 左边放 i 个
            j = total_left - i           # nums2 左边放 j 个
            L1 = nums1[i - 1] if i > 0 else -INF
            R1 = nums1[i]     if i < m else INF
            L2 = nums2[j - 1] if j > 0 else -INF
            R2 = nums2[j]     if j < n else INF
            if L1 <= R2 and L2 <= R1:    # 找到正确切分
                if (m + n) % 2 == 1:
                    return float(max(L1, L2))
                return (max(L1, L2) + min(R1, R2)) / 2
            elif L1 > R2:
                hi = i - 1               # i 太大
            else:
                lo = i + 1               # i 太小
        return 0.0""",
        "code_cpp": """class Solution {
public:
    double findMedianSortedArrays(vector<int>& a, vector<int>& b) {
        if (a.size() > b.size()) swap(a, b);
        int m = a.size(), n = b.size();
        int total_left = (m + n + 1) / 2;
        const long INF = LONG_MAX;
        int lo = 0, hi = m;
        while (lo <= hi) {
            int i = (lo + hi) / 2;       // a 左边放 i 个
            int j = total_left - i;      // b 左边放 j 个
            long L1 = (i > 0) ? a[i - 1] : -INF;
            long R1 = (i < m) ? a[i]     :  INF;
            long L2 = (j > 0) ? b[j - 1] : -INF;
            long R2 = (j < n) ? b[j]     :  INF;
            if (L1 <= R2 && L2 <= R1) {
                if ((m + n) % 2) return max(L1, L2);
                return (max(L1, L2) + min(R1, R2)) / 2.0;
            } else if (L1 > R2) hi = i - 1;
            else lo = i + 1;
        }
        return 0.0;
    }
};
// 时间 O(log(min(m,n)))，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 一定在<b>较短</b>数组上二分，否则 j 可能为负越界。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 切分越界处用 ±∞ 兜底，避免访问 nums[-1] 或 nums[m]。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> <code>total_left</code> 用 <code>(m+n+1)//2</code>，奇偶统一，奇数时中位数落在左半最大值。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：一个数组为空</div>
    <code>nums1 = [], nums2 = [1] → 1.0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：不重叠</div>
    <code>nums1 = [1,2], nums2 = [3,4] → 2.5</code>
</div>""",
    },

    "longest-palindromic-substring": {
        "type": "中心扩展",
        "difficulty": "中等",
        "frontend_id": "5",
        "title": "最长回文子串",
        "time_complexity": "O(n²)",
        "space_complexity": "O(1)",
        "description": """<p>给你一个字符串 <code>s</code>，找到 <code>s</code> 中最长的<b>回文子串</b>。回文是指正着读和反着读都一样的字符串。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：s = "babad"</div>
    <div class="example-output">输出："bab"（"aba" 也是有效答案）</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：s = "cbbd"</div>
    <div class="example-output">输出："bb"</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>l, r</code></td><td>int</td><td><b>定义</b>：从某中心向两侧扩展时的左右指针<br><b>维护</b>：扩展过程中 s[l..r] 始终是回文<br><b>更新</b>：只要 s[l]==s[r] 就 l--、r++</td></tr>
    <tr><td><code>start,end</code></td><td>int</td><td><b>定义</b>：目前发现的最长回文子串区间<br><b>维护</b>：始终记录最长的一段<br><b>更新</b>：某次扩展得到更长回文时更新</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：枚举所有子串再逐个判断是否回文，O(n³)。</p>
<p class="thinking-step">2. 回文有对称性：从中心往两边扩展，天然是回文，不必重复判断。</p>
<p class="thinking-step">3. 中心有两类：奇数长度以单个字符为中心，偶数长度以两个字符之间为中心。</p>
<p class="thinking-step">4. 枚举每个中心（共 2n-1 个）向外扩展，取最长的一段，O(n²) 时间、O(1) 空间。</p>""",
        "code_steps": """<p class="code-step">1. 写一个 <code>expand(l, r)</code>：当 <code>s[l]==s[r]</code> 时 l--、r++，返回最长回文区间</p>
<p class="code-step">2. 遍历每个 <code>i</code>：以 (i, i) 为中心求奇数回文</p>
<p class="code-step">3. 以 (i, i+1) 为中心求偶数回文</p>
<p class="code-step">4. 用更长者更新 <code>start, end</code>，最后返回 <code>s[start:end+1]</code></p>""",
        "code_python": """class Solution:
    def longestPalindrome(self, s: str) -> str:
        start, end = 0, 0   # 最长回文区间 [start, end]

        def expand(l: int, r: int):
            # 从中心向两侧扩展，返回最长回文的 (左, 右)
            while l >= 0 and r < len(s) and s[l] == s[r]:
                l -= 1
                r += 1
            return l + 1, r - 1

        for i in range(len(s)):
            l1, r1 = expand(i, i)       # 奇数长度中心
            if r1 - l1 > end - start:
                start, end = l1, r1
            l2, r2 = expand(i, i + 1)   # 偶数长度中心
            if r2 - l2 > end - start:
                start, end = l2, r2
        return s[start:end + 1]""",
        "code_cpp": """class Solution {
public:
    string longestPalindrome(string s) {
        int start = 0, maxLen = 1;
        auto expand = [&](int l, int r) {
            while (l >= 0 && r < (int)s.size() && s[l] == s[r]) { l--; r++; }
            if (r - l - 1 > maxLen) { maxLen = r - l - 1; start = l + 1; }
        };
        for (int i = 0; i < (int)s.size(); i++) {
            expand(i, i);       // 奇数长度
            expand(i, i + 1);   // 偶数长度
        }
        return s.substr(start, maxLen);
    }
};
// 时间 O(n²)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 别漏掉偶数长度中心 (i, i+1)，否则 "bb" 这类会漏解。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 扩展结束时循环多走了一步，真正的回文区间是 <code>[l+1, r-1]</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 空串或单字符要能正确返回（maxLen 初始设 1，空串单独处理）。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：整体回文</div>
    <code>s = "aba" → "aba"</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：无长回文</div>
    <code>s = "abc" → "a"（任意单字符）</code>
</div>""",
    },

    "zigzag-conversion": {
        "type": "字符串模拟",
        "difficulty": "中等",
        "frontend_id": "6",
        "title": "Z 字形变换",
        "time_complexity": "O(n)",
        "space_complexity": "O(n)",
        "description": """<p>将一个给定字符串 <code>s</code> 根据给定的行数 <code>numRows</code>，以从上往下、从左到右进行 Z 字形排列后，按行读取拼接成新字符串并返回。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：s = "PAYPALISHIRING", numRows = 3</div>
    <div class="example-output">输出："PAHNAPLSIIGYIR"</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：s = "PAYPALISHIRING", numRows = 4</div>
    <div class="example-output">输出："PINALSIGYAHRPI"</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>rows</code></td><td>string[]</td><td><b>定义</b>：每一行按顺序累积的字符<br><b>维护</b>：第 r 行拿到所有落在该行的字符<br><b>更新</b>：每个字符追加到 rows[当前行]</td></tr>
    <tr><td><code>r</code></td><td>int</td><td><b>定义</b>：当前字符应放的行号<br><b>维护</b>：在 0 和 numRows-1 之间来回<br><b>更新</b>：r += step</td></tr>
    <tr><td><code>step</code></td><td>int</td><td><b>定义</b>：行号移动方向（+1 向下 / -1 向上）<br><b>维护</b>：到顶或到底时翻转<br><b>更新</b>：r==0 时置 +1，r==numRows-1 时置 -1</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 与其去推每个字符在 Z 形里的坐标公式，不如直接模拟「走 Z 字」的过程。</p>
<p class="thinking-step">2. 一个指针在行号上下移动：到第 0 行就向下走，到最后一行就向上走。</p>
<p class="thinking-step">3. 把每个字符按当前行号追加到对应行的缓冲区。</p>
<p class="thinking-step">4. 最后把所有行拼起来即可。numRows == 1 时没有折返，直接返回原串。</p>""",
        "code_steps": """<p class="code-step">1. 特判 <code>numRows == 1</code> 直接返回 s</p>
<p class="code-step">2. 建 <code>rows</code> 数组，<code>r = 0</code>，<code>step = 1</code></p>
<p class="code-step">3. 遍历每个字符，追加到 <code>rows[r]</code></p>
<p class="code-step">4. 到边界翻转方向：<code>r==0 → step=1</code>，<code>r==numRows-1 → step=-1</code>；然后 <code>r += step</code></p>
<p class="code-step">5. 拼接所有行返回</p>""",
        "code_python": """class Solution:
    def convert(self, s: str, numRows: int) -> str:
        if numRows == 1:
            return s
        rows = [''] * numRows   # 每一行累积的字符
        r = 0                   # 当前行号
        step = 1                # 方向：+1 向下，-1 向上
        for c in s:
            rows[r] += c
            if r == 0:
                step = 1
            elif r == numRows - 1:
                step = -1
            r += step
        return ''.join(rows)""",
        "code_cpp": """class Solution {
public:
    string convert(string s, int numRows) {
        if (numRows == 1) return s;
        vector<string> rows(numRows);
        int r = 0, step = 1;
        for (char c : s) {
            rows[r] += c;
            if (r == 0) step = 1;
            else if (r == numRows - 1) step = -1;
            r += step;
        }
        string ans;
        for (auto& row : rows) ans += row;
        return ans;
    }
};
// 时间 O(n)，空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 必须特判 <code>numRows == 1</code>，否则 step 永远翻转不了会死循环/越界。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 翻转方向的判断要在移动 r 之前做。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 直接模拟比推坐标公式更不易错，代码更短。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单行</div>
    <code>s = "ABCD", numRows = 1 → "ABCD"</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：行数大于长度</div>
    <code>s = "AB", numRows = 5 → "AB"</code>
</div>""",
    },

    "reverse-integer": {
        "type": "数学模拟",
        "difficulty": "中等",
        "frontend_id": "7",
        "title": "整数反转",
        "time_complexity": "O(log|x|)",
        "space_complexity": "O(1)",
        "description": """<p>给你一个 32 位的有符号整数 <code>x</code>，返回将 <code>x</code> 中的数字部分反转后的结果。如果反转后整数超过 32 位有符号整数的范围 [−2³¹, 2³¹−1]，就返回 <code>0</code>。假设环境不允许存储 64 位整数。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：x = 123</div>
    <div class="example-output">输出：321</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：x = -123</div>
    <div class="example-output">输出：-321</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：x = 120</div>
    <div class="example-output">输出：21</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>rev</code></td><td>int</td><td><b>定义</b>：已经反转好的部分<br><b>维护</b>：每弹出 x 的一位就接到 rev 末尾<br><b>更新</b>：rev = rev * 10 + digit</td></tr>
    <tr><td><code>digit</code></td><td>int</td><td><b>定义</b>：x 当前的最低位<br><b>维护</b>：每轮取 x % 10<br><b>更新</b>：取完后 x //= 10</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 反转数字就是不断「弹出 x 的最低位、推到结果 rev 的最低位」。</p>
<p class="thinking-step">2. 难点是 32 位溢出：不能先算完再判断，因为中间就可能溢出。</p>
<p class="thinking-step">3. 在 <code>rev = rev*10 + digit</code> 之前先判断：若 rev 已经超过 INT_MAX/10，或等于且下一位过大，就必然溢出，返回 0。</p>
<p class="thinking-step">4. Python 没有溢出，但仍按题意在结果超出 32 位范围时返回 0。</p>""",
        "code_steps": """<p class="code-step">1. 取符号，转成绝对值处理（Python）；C++ 用带符号取模</p>
<p class="code-step">2. 循环：<code>digit = x % 10</code>，<code>x //= 10</code></p>
<p class="code-step">3. 更新前先做溢出判断，安全后 <code>rev = rev*10 + digit</code></p>
<p class="code-step">4. 返回 rev（越界返回 0）</p>""",
        "code_python": """class Solution:
    def reverse(self, x: int) -> int:
        INT_MIN, INT_MAX = -2**31, 2**31 - 1
        sign = -1 if x < 0 else 1
        x = abs(x)
        rev = 0
        while x:
            rev = rev * 10 + x % 10
            x //= 10
        rev *= sign
        return rev if INT_MIN <= rev <= INT_MAX else 0""",
        "code_cpp": """class Solution {
public:
    int reverse(int x) {
        int rev = 0;
        while (x != 0) {
            int digit = x % 10;   // C++ 对负数取模结果为负，符号自然保留
            x /= 10;
            // 溢出判断必须在更新之前
            if (rev > INT_MAX / 10 || (rev == INT_MAX / 10 && digit > 7)) return 0;
            if (rev < INT_MIN / 10 || (rev == INT_MIN / 10 && digit < -8)) return 0;
            rev = rev * 10 + digit;
        }
        return rev;
    }
};
// 时间 O(log|x|)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 溢出判断必须在 <code>rev*10+digit</code> 之前，否则中间结果已经溢出（题设不许用 64 位）。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> INT_MAX 末位是 7、INT_MIN 末位是 8，边界时要单独比较最后一位。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 末尾有 0 会自然消失（120 → 21），无需特殊处理。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：反转后溢出</div>
    <code>x = 1534236469 → 0（超过 INT_MAX）</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：末尾为 0</div>
    <code>x = 120 → 21</code>
</div>""",
    },

    "string-to-integer-atoi": {
        "type": "字符串模拟",
        "difficulty": "中等",
        "frontend_id": "8",
        "title": "字符串转换整数 (atoi)",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>请你实现一个 <code>myAtoi(string s)</code> 函数，将字符串转换成一个 32 位有符号整数。规则：先丢弃前导空格；然后可选地读取一个正负号；接着尽可能多地读取连续数字；将结果限制在 [−2³¹, 2³¹−1] 内，越界则取边界值。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：s = "42"</div>
    <div class="example-output">输出：42</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：s = "   -42 abc"</div>
    <div class="example-output">输出：-42</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：s = "words and 987"</div>
    <div class="example-output">输出：0（第一个非空字符不是数字或符号）</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：当前扫描到的位置<br><b>维护</b>：依次跳过空格、符号、数字<br><b>更新</b>：每处理一个字符 i++</td></tr>
    <tr><td><code>sign</code></td><td>int</td><td><b>定义</b>：正负号（+1 / -1）<br><b>维护</b>：只在符号位设置一次<br><b>更新</b>：遇到 '-' 置 -1，'+' 置 +1</td></tr>
    <tr><td><code>num</code></td><td>int</td><td><b>定义</b>：目前累积的数字（绝对值）<br><b>维护</b>：每读一位 num = num*10 + 该位<br><b>更新</b>：累积后立即用 sign*num 判断是否越界并截断</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 这是一道模拟题，关键是严格按「空格 → 符号 → 数字」的顺序处理，遇到非法就停。</p>
<p class="thinking-step">2. 只在开头跳一次前导空格；符号最多一个；数字一直读到非数字为止。</p>
<p class="thinking-step">3. 溢出处理：每累加一位就检查 sign*num 是否已超出 32 位范围，超了直接返回边界值。</p>
<p class="thinking-step">4. 首个有效字符若不是数字或符号，直接返回 0。</p>""",
        "code_steps": """<p class="code-step">1. <code>i = 0</code>，跳过所有前导空格</p>
<p class="code-step">2. 若当前是 '+'/'-'，记录 <code>sign</code> 并 i++</p>
<p class="code-step">3. 循环读数字：<code>num = num*10 + (c - '0')</code></p>
<p class="code-step">4. 每步判断 <code>sign*num</code> 是否 &le; INT_MIN 或 &ge; INT_MAX，越界返回边界</p>
<p class="code-step">5. 返回 <code>sign * num</code></p>""",
        "code_python": """class Solution:
    def myAtoi(self, s: str) -> int:
        INT_MIN, INT_MAX = -2**31, 2**31 - 1
        i, n = 0, len(s)
        while i < n and s[i] == ' ':      # 1. 跳过前导空格
            i += 1
        sign = 1
        if i < n and s[i] in '+-':        # 2. 处理符号
            sign = -1 if s[i] == '-' else 1
            i += 1
        num = 0
        while i < n and s[i].isdigit():   # 3. 逐位累积
            num = num * 10 + int(s[i])
            i += 1
            if sign * num <= INT_MIN:     # 4. 提前判溢出并截断
                return INT_MIN
            if sign * num >= INT_MAX:
                return INT_MAX
        return sign * num""",
        "code_cpp": """class Solution {
public:
    int myAtoi(string s) {
        int i = 0, n = s.size();
        while (i < n && s[i] == ' ') i++;        // 1. 跳过空格
        int sign = 1;
        if (i < n && (s[i] == '+' || s[i] == '-')) {
            sign = (s[i] == '-') ? -1 : 1;       // 2. 符号
            i++;
        }
        long num = 0;                            // 用 long 累积防溢出
        while (i < n && isdigit(s[i])) {
            num = num * 10 + (s[i] - '0');       // 3. 累积
            i++;
            if (sign * num <= INT_MIN) return INT_MIN;   // 4. 截断
            if (sign * num >= INT_MAX) return INT_MAX;
        }
        return (int)(sign * num);
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 前导空格只在最开头跳；数字中间或之后的空格意味着结束。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 符号最多一个，"+-2" 这类第二个符号即非法，停止读取。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 边累积边判溢出并截断到 INT_MIN/INT_MAX，不要等全部读完再判。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：仅空格</div>
    <code>s = "   " → 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：正溢出</div>
    <code>s = "91283472332" → 2147483647</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：符号后无数字</div>
    <code>s = "+" → 0</code>
</div>""",
    },

    "palindrome-number": {
        "type": "数学模拟",
        "difficulty": "简单",
        "frontend_id": "9",
        "title": "回文数",
        "time_complexity": "O(log₁₀ n)",
        "space_complexity": "O(1)",
        "description": """<p>给你一个整数 <code>x</code>，如果 <code>x</code> 是一个<b>回文整数</b>，返回 <code>true</code>；否则返回 <code>false</code>。回文数是指正序（从左向右）和倒序（从右向左）读都一样的整数。例如 <code>121</code> 是回文，而 <code>123</code> 不是。<b>进阶：能不能把整数转为字符串来解决？</b></p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：x = 121</div>
    <div class="example-output">输出：true</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：x = -121</div>
    <div class="example-output">输出：false（从右往左读是 121-，不是回文）</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：x = 10</div>
    <div class="example-output">输出：false（从右往左读是 01）</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>reverted</code></td><td>int</td><td><b>定义</b>：数字<b>后半部分</b>反转后的值<br><b>维护</b>：每轮把 x 的当前末位接到 reverted 末尾<br><b>更新</b>：reverted = reverted * 10 + x % 10</td></tr>
    <tr><td><code>x</code></td><td>int</td><td><b>定义</b>：尚未处理的<b>前半部分</b><br><b>维护</b>：每轮去掉一个末位<br><b>更新</b>：x //= 10，当 x &le; reverted 时循环停止（已过半）</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：把整数转成字符串，判断是否与其反转相等——但进阶要求不借助字符串。</p>
<p class="thinking-step">2. 反转整个数字再比较？可能溢出。观察到：只需反转「后半部分」，再和「前半部分」比即可。</p>
<p class="thinking-step">3. 负数一定不是回文；末位是 0 且本身非 0 的数（如 10、100）也不是（首位不能是 0）。</p>
<p class="thinking-step">4. 一边砍掉 x 的末位、一边拼到 reverted，当 reverted 追上或超过 x 时正好过半，停止。</p>""",
        "code_steps": """<p class="code-step">1. 特判：<code>x &lt; 0</code> 或 <code>(x % 10 == 0 且 x != 0)</code> 直接返回 false</p>
<p class="code-step">2. 循环 <code>while x &gt; reverted</code>：<code>reverted = reverted*10 + x%10</code>，<code>x //= 10</code></p>
<p class="code-step">3. 偶数位：<code>x == reverted</code>；奇数位：中间位在 reverted 上，用 <code>x == reverted // 10</code> 去掉它</p>
<p class="code-step">4. 两者任一成立即为回文</p>""",
        "code_python": """class Solution:
    def isPalindrome(self, x: int) -> bool:
        # 负数，或末位为 0 但本身非 0（如 10），都不是回文
        if x < 0 or (x % 10 == 0 and x != 0):
            return False
        reverted = 0  # 后半部分反转值
        while x > reverted:
            reverted = reverted * 10 + x % 10
            x //= 10
        # 偶数位长度 x == reverted；奇数位长度去掉中间位 reverted // 10
        return x == reverted or x == reverted // 10""",
        "code_cpp": """class Solution {
public:
    bool isPalindrome(int x) {
        // 负数，或末位为 0 但本身非 0，都不是回文
        if (x < 0 || (x % 10 == 0 && x != 0)) return false;
        int reverted = 0;  // 后半部分反转值
        while (x > reverted) {
            reverted = reverted * 10 + x % 10;
            x /= 10;
        }
        // 偶数位 x == reverted；奇数位去掉中间位 reverted / 10
        return x == reverted || x == reverted / 10;
    }
};
// 时间 O(log₁₀ n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 负数不是回文；末位为 0 且非 0 的数（10、120）也不是，必须先特判。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 只反转一半可避免整型溢出，比反转整个数字更稳。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 奇数位时中间那位落在 reverted 上，比较时要用 <code>reverted // 10</code> 去掉。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单个数字</div>
    <code>x = 0 → true</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：奇数位回文</div>
    <code>x = 12321 → true（reverted=123，x=12，12==123//10）</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：末位为 0</div>
    <code>x = 10 → false</code>
</div>""",
    },

    "regular-expression-matching": {
        "type": "二维DP",
        "difficulty": "困难",
        "frontend_id": "10",
        "title": "正则表达式匹配",
        "time_complexity": "O(mn)",
        "space_complexity": "O(mn) / O(n)",
        "description": """<p>给你一个字符串 <code>s</code> 和一个字符规律 <code>p</code>，请你来实现一个支持 <code>'.'</code> 和 <code>'*'</code> 的正则表达式匹配。</p>
<ul>
<li><code>'.'</code> 匹配任意单个字符</li>
<li><code>'*'</code> 匹配零个或多个前面的那一个元素</li>
</ul>
<p>返回一个布尔值，表示匹配是否覆盖整个输入字符串（而非部分）。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：s = "aa", p = "a"</div>
    <div class="example-output">输出：false</div>
    <div class="example-explain">"a" 无法匹配 "aa" 整个字符串。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：s = "aa", p = "a*"</div>
    <div class="example-output">输出：true</div>
    <div class="example-explain">因为 '*' 代表可以匹配零个或多个前面的那一个元素，在这里前面的元素就是 'a'。因此，字符串 "aa" 可被视为 'a' 重复了一次。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：s = "ab", p = ".*"</div>
    <div class="example-output">输出：true</div>
    <div class="example-explain">".*" 表示可匹配零个或多个（'*'）任意字符（'.'）。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>dp[i][j]</code></td><td>bool[][]</td><td><b>定义</b>：<code>s</code> 的前 <code>i</code> 个字符能否被 <code>p</code> 的前 <code>j</code> 个字符<b>完整</b>匹配<br><b>维护</b>：只依赖更小的子问题 <code>dp[i-1][j-1]</code>、<code>dp[i][j-2]</code>、<code>dp[i-1][j]</code><br><b>更新</b>：若 <code>p[j-1]</code> 是普通字符或 <code>'.'</code>，看当前位能否对上并继承 <code>dp[i-1][j-1]</code>；若是 <code>'*'</code>，先尝试「匹配 0 次」(<code>dp[i][j-2]</code>)，再尝试「多匹配 1 个」(<code>dp[i-1][j]</code>)</td></tr>
    <tr><td><code>i, j</code></td><td>int</td><td><b>定义</b>：分别表示已消耗的 <code>s</code> 前缀长度、<code>p</code> 前缀长度<br><b>维护</b>：<code>i</code> 从 0 到 <code>m</code>，<code>j</code> 从 0 到 <code>n</code> 递增填表<br><b>更新</b>：答案在 <code>dp[m][n]</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：遇到 <code>'*'</code> 就递归枚举「匹配 0 次 / 1 次 / 2 次…」，指数级回溯，<code>s=20, p=20</code> 也会超时。</p>
<p class="thinking-step">2. 重复在哪里？同样的 <code>(i, j)</code>（还剩多少 <code>s</code>、还剩多少 <code>p</code>）会被反复访问——典型重叠子问题。</p>
<p class="thinking-step">3. 子问题定义：「<code>s</code> 的前 <code>i</code> 个能否被 <code>p</code> 的前 <code>j</code> 个完整匹配？」自然落到二维 DP。</p>
<p class="thinking-step">4. 难点在 <code>'*'</code>：它永远跟在「前一个字符」后面，可以吃掉 0 个（直接看 <code>dp[i][j-2]</code>），也可以再多吃 1 个当前字符（看 <code>dp[i-1][j]</code> 且 <code>s[i-1]</code> 与 <code>p[j-2]</code> 能匹配）。</p>
<p class="thinking-step">5. 边界：<code>dp[0][0]=true</code>；空串匹配 <code>a*b*c*</code> 这类模式时，只有遇到 <code>'*'</code> 才能跳过一对字符：<code>dp[0][j] = dp[0][j-2]</code>。</p>""",
        "code_steps": """<p class="code-step">1. 建表 <code>dp[(m+1)][(n+1)]</code>，<code>dp[0][0]=true</code></p>
<p class="code-step">2. 初始化第 0 行：若 <code>p[j-1]=='*'</code>，则 <code>dp[0][j] = dp[0][j-2]</code>（空串吃掉 <code>x*</code>）</p>
<p class="code-step">3. 双重循环填表：若 <code>p[j-1]=='*'</code>，先 <code>dp[i][j]=dp[i][j-2]</code>，再若 <code>s[i-1]</code> 与 <code>p[j-2]</code> 匹配则 <code>dp[i][j] |= dp[i-1][j]</code></p>
<p class="code-step">4. 否则若当前字符能匹配，<code>dp[i][j] = dp[i-1][j-1]</code></p>
<p class="code-step">5. 返回 <code>dp[m][n]</code></p>""",
        "code_python": """class Solution:
    def isMatch(self, s: str, p: str) -> bool:
        m, n = len(s), len(p)
        # dp[i][j]：s 前 i 个字符能否被 p 前 j 个完整匹配
        dp = [[False] * (n + 1) for _ in range(m + 1)]
        dp[0][0] = True

        # 空串匹配 a*b*、.* 等：只有 '*' 能跳过前一个字符
        for j in range(2, n + 1):
            if p[j - 1] == '*':
                dp[0][j] = dp[0][j - 2]

        for i in range(1, m + 1):
            for j in range(1, n + 1):
                if p[j - 1] == '*':
                    # 匹配 0 次：直接跳过 "x*"
                    dp[i][j] = dp[i][j - 2]
                    # 多匹配 1 个：s[i-1] 与 p[j-2] 能对上
                    if p[j - 2] == '.' or s[i - 1] == p[j - 2]:
                        dp[i][j] = dp[i][j] or dp[i - 1][j]
                elif p[j - 1] == '.' or s[i - 1] == p[j - 1]:
                    dp[i][j] = dp[i - 1][j - 1]

        return dp[m][n]""",
        "code_cpp": """class Solution {
public:
    bool isMatch(string s, string p) {
        int m = s.size(), n = p.size();
        vector<vector<bool>> dp(m + 1, vector<bool>(n + 1, false));
        dp[0][0] = true;

        for (int j = 2; j <= n; j++) {
            if (p[j - 1] == '*')
                dp[0][j] = dp[0][j - 2];
        }

        for (int i = 1; i <= m; i++) {
            for (int j = 1; j <= n; j++) {
                if (p[j - 1] == '*') {
                    dp[i][j] = dp[i][j - 2];
                    if (p[j - 2] == '.' || s[i - 1] == p[j - 2])
                        dp[i][j] = dp[i][j] || dp[i - 1][j];
                } else if (p[j - 1] == '.' || s[i - 1] == p[j - 1]) {
                    dp[i][j] = dp[i - 1][j - 1];
                }
            }
        }
        return dp[m][n];
    }
};
// 时间 O(mn)，空间 O(mn)，可滚动数组优化到 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> <code>'*'</code> 永远绑定它<b>前面</b>的那个字符，转移时看的是 <code>p[j-2]</code>，不是 <code>p[j-1]</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 遇到 <code>'*'</code> 要先处理「匹配 0 次」(<code>dp[i][j-2]</code>)，再考虑「多吃一个」；顺序写反容易漏状态。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 空串行初始化不能漏：像 <code>"a*b*"</code>、<code>".*"</code> 对空串也应为 true，只有 <code>p[j-1]=='*'</code> 时才能 <code>dp[0][j]=dp[0][j-2]</code>。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：模式比串长</div>
    <code>s = "a", p = "aa" → false</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：.* 通吃</div>
    <code>s = "mississippi", p = "mis*is*p*." → false（* 不能跨字符乱配）</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：空串 + 纯星号模式</div>
    <code>s = "", p = "a*b*" → true</code>
</div>""",
    },
    "container-with-most-water": {
        "type": "双指针",
        "difficulty": "中等",
        "frontend_id": "11",
        "title": "盛最多水的容器",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>给定一个长度为 <code>n</code> 的整数数组 <code>height</code>。有 <code>n</code> 条垂线，第 <code>i</code> 条线的两个端点是 <code>(i, 0)</code> 和 <code>(i, height[i])</code>。</p>
<p>找出其中的两条线，使得它们与 <code>x</code> 轴共同构成的容器可以容纳最多的水。</p>
<p>返回容器可以储存的最大水量。</p>
<p><strong>说明：</strong>你不能倾斜容器。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：height = [1,8,6,2,5,4,8,3,7]</div>
    <div class="example-output">输出：49</div>
    <div class="example-explain">垂直线代表输入数组 [1,8,6,2,5,4,8,3,7]。在此情况下，容器能够容纳水（表示为蓝色部分）的最大值为 49（索引 1 和 8 之间，min(8,7)×7=49）。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：height = [1,1]</div>
    <div class="example-output">输出：1</div>
    <div class="example-explain">两条线高度均为 1，宽度为 1，面积为 1。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>l, r</code></td><td>int</td><td><b>定义</b>：左右两条候选垂线的下标，当前考虑的容器边界<br><b>维护</b>：初始 <code>l=0, r=n-1</code>，每次向内移动<b>较短</b>一侧的指针<br><b>更新</b>：当 <code>height[l] &lt;= height[r]</code> 时 <code>l++</code>，否则 <code>r--</code></td></tr>
    <tr><td><code>ans</code></td><td>int</td><td><b>定义</b>：遍历过程中见过的最大容器面积<br><b>维护</b>：每轮用当前 <code>(l, r)</code> 计算面积并与 <code>ans</code> 取 max<br><b>更新</b>：<code>ans = max(ans, min(height[l], height[r]) * (r - l))</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：枚举所有线对 <code>(i, j)</code>，面积 <code>min(height[i], height[j]) × (j-i)</code>，双重循环 O(n²)，<code>n=10⁵</code> 会超时。</p>
<p class="thinking-step">2. 重复在哪里？固定 <code>l</code> 时从右往左扫 <code>r</code>，和固定 <code>r</code> 从左往右扫 <code>l</code> 本质一样——都在暴力枚举宽度。</p>
<p class="thinking-step">3. 双指针：从两端出发，宽度最大；要尝试更大面积只能缩宽度，所以每次必须移动一侧指针。</p>
<p class="thinking-step">4. 贪心关键：移动<b>较短</b>的那一侧。较短边是当前容器的「短板」，留着它面积不可能变大（宽度还变小了）；移走短板才有机会遇到更高的线。</p>
<p class="thinking-step">5. 正确性直觉：若移走较长边，宽度 -1 且高度仍受短板限制，面积一定不比现在大，可以安全丢弃这一侧的所有配对。</p>""",
        "code_steps": """<p class="code-step">1. 初始化 <code>l=0, r=n-1, ans=0</code></p>
<p class="code-step">2. 当 <code>l &lt; r</code>：计算 <code>area = min(height[l], height[r]) * (r - l)</code>，更新 <code>ans</code></p>
<p class="code-step">3. 若 <code>height[l] &lt;= height[r]</code>，<code>l++</code>；否则 <code>r--</code></p>
<p class="code-step">4. 循环结束返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def maxArea(self, height: List[int]) -> int:
        l, r = 0, len(height) - 1
        ans = 0
        while l < r:
            # 当前容器面积：短板高度 × 宽度
            h = min(height[l], height[r])
            ans = max(ans, h * (r - l))
            # 移动较短一侧，才可能找到更大面积
            if height[l] <= height[r]:
                l += 1
            else:
                r -= 1
        return ans""",
        "code_cpp": """class Solution {
public:
    int maxArea(vector<int>& height) {
        int l = 0, r = height.size() - 1;
        int ans = 0;
        while (l < r) {
            int h = min(height[l], height[r]);
            ans = max(ans, h * (r - l));
            if (height[l] <= height[r])
                l++;
            else
                r--;
        }
        return ans;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 面积公式是 <code>min(左高, 右高) × 宽度</code>，不是 <code>max</code> 或两高之和。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 移动指针时应移<b>较短</b>一侧（相等时移哪边都行，习惯 <code>l++</code>）；移较长一侧会漏掉更优解。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 循环条件是 <code>l &lt; r</code> 而非 <code>l &lt;= r</code>，至少两条线才能构成容器。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：最短数组</div>
    <code>height = [1, 1] → 1</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单调递增</div>
    <code>height = [1, 2, 3, 4, 5] → 6</code>（首尾 min(1,5)×4=4，但中间 2 和 5 可得 6）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：含零高度</div>
    <code>height = [0, 2, 0] → 0</code>（与 0 高度线构成的容器面积为 0）
</div>""",
    },

    "integer-to-roman": {
        "type": "数学模拟",
        "difficulty": "中等",
        "frontend_id": "12",
        "title": "整数转罗马数字",
        "time_complexity": "O(1)",
        "space_complexity": "O(1)",
        "description": """<p>七个不同的符号代表罗马数字，其值如下：</p>
<table>
<thead><tr><th>符号</th><th>值</th></tr></thead>
<tbody>
<tr><td>I</td><td>1</td></tr>
<tr><td>V</td><td>5</td></tr>
<tr><td>X</td><td>10</td></tr>
<tr><td>L</td><td>50</td></tr>
<tr><td>C</td><td>100</td></tr>
<tr><td>D</td><td>500</td></tr>
<tr><td>M</td><td>1000</td></tr>
</tbody>
</table>
<p>罗马数字通过从最高到最低的小数位值转换形成。规则如下：</p>
<ul>
<li>若该值不是以 4 或 9 开头，选择可从输入中减去的最大符号，附加到结果并减去其值。</li>
<li>若该值以 4 或 9 开头，使用减法形式（如 4=IV，9=IX，40=XL，90=XC，400=CD，900=CM）。</li>
<li>符号 I、X、C、M 最多连续出现 3 次；V、L、D 不能连续出现。</li>
</ul>
<p>给定一个整数，将其转换为罗马数字。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：num = 3749</div>
    <div class="example-output">输出："MMMDCCXLIX"</div>
    <div class="example-explain">3000=MMM，700=DCC，40=XL，9=IX。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：num = 58</div>
    <div class="example-output">输出："LVIII"</div>
    <div class="example-explain">50=L，8=VIII。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：num = 1994</div>
    <div class="example-output">输出："MCMXCIV"</div>
    <div class="example-explain">1000=M，900=CM，90=XC，4=IV。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>vals, syms</code></td><td>int[], string[]</td><td><b>定义</b>：预置的「数值-符号」对，按从大到小排列，含减法形式（900=CM 等）<br><b>维护</b>：固定不变，覆盖 1~3999 所有合法片段<br><b>更新</b>：无需更新，遍历时按下标 <code>i</code> 依次尝试</td></tr>
    <tr><td><code>num</code></td><td>int</td><td><b>定义</b>：待转换的剩余整数值<br><b>维护</b>：每拼出一个符号就从 <code>num</code> 中减去对应数值<br><b>更新</b>：<code>num -= vals[i]</code>，直到 <code>num == 0</code></td></tr>
    <tr><td><code>res</code></td><td>string</td><td><b>定义</b>：已拼接的罗马数字结果<br><b>维护</b>：每次确定一个符号后追加到末尾<br><b>更新</b>：<code>res += syms[i]</code></td></tr>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：当前尝试的「数值-符号」对下标<br><b>维护</b>：从 0 遍历到末尾；同一 <code>i</code> 可重复使用（如 3000 拼三次 M）<br><b>更新</b>：当 <code>num &lt; vals[i]</code> 时 <code>i++</code> 尝试更小的值</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：把 1~3999 每个数都预转成罗马串存哈希表，查询 O(1)——可行但毫无算法味，也学不到转换规则。</p>
<p class="thinking-step">2. 按位拆分？个位、十位、百位、千位分别映射——可以，但要手写 4×10 种情况（含 4、9 的减法形式），代码冗长易错。</p>
<p class="thinking-step">3. 关键观察：罗马数字是<b>贪心</b>的——每次取不超过当前 <code>num</code> 的最大「合法片段」（1000/900/500/400/.../1），拼上对应符号，减去该值，重复直到 <code>num=0</code>。</p>
<p class="thinking-step">4. 为什么贪心正确？合法片段集合固定且有序，每次取最大片段等价于从高位到低位逐段分解，与手工转换一致。</p>
<p class="thinking-step">5. 实现技巧：把减法形式（900、400、90、40、9、4）也放进值数组，这样内层只需 <code>while num &gt;= vals[i]</code> 循环，无需特判 4 和 9。</p>""",
        "code_steps": """<p class="code-step">1. 预置 <code>vals = [1000,900,500,400,100,90,50,40,10,9,5,4,1]</code> 和对应 <code>syms</code></p>
<p class="code-step">2. 初始化空字符串 <code>res</code>，<code>i = 0</code></p>
<p class="code-step">3. 当 <code>num &gt; 0</code>：若 <code>num &gt;= vals[i]</code>，则 <code>res += syms[i]</code>，<code>num -= vals[i]</code>；否则 <code>i++</code></p>
<p class="code-step">4. <code>num == 0</code> 时返回 <code>res</code></p>""",
        "code_python": """class Solution:
    def intToRoman(self, num: int) -> str:
        vals = [1000, 900, 500, 400, 100, 90, 50, 40, 10, 9, 5, 4, 1]
        syms = ["M", "CM", "D", "CD", "C", "XC", "L", "XL", "X", "IX", "V", "IV", "I"]
        res = []
        i = 0
        while num > 0:
            # 当前值能拼就拼，同一符号可重复（如 3000 → MMM）
            while num >= vals[i]:
                res.append(syms[i])
                num -= vals[i]
            i += 1
        return "".join(res)""",
        "code_cpp": """class Solution {
public:
    string intToRoman(int num) {
        vector<int> vals = {1000, 900, 500, 400, 100, 90, 50, 40, 10, 9, 5, 4, 1};
        vector<string> syms = {"M", "CM", "D", "CD", "C", "XC", "L", "XL", "X", "IX", "V", "IV", "I"};
        string res;
        for (int i = 0; num > 0; ++i) {
            while (num >= vals[i]) {
                res += syms[i];
                num -= vals[i];
            }
        }
        return res;
    }
};
// 时间 O(1)（最多 15 次外层 + 常数次内层），空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 值数组必须包含减法形式（900、400、90、40、9、4），否则 4 和 9 无法正确表示。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 内层用 <code>while num &gt;= vals[i]</code> 而非 <code>if</code>，否则 3000 只能拼一个 M。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 值数组必须从大到小排列；从小到大会导致先拼 I 再拼 V，结果错误。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：最小值</div>
    <code>num = 1 → "I"</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：减法形式 4 和 9</div>
    <code>num = 4 → "IV"</code>，<code>num = 9 → "IX"</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：最大值</div>
    <code>num = 3999 → "MMMCMXCIX"</code>（含 900、90、9 三种减法形式）
</div>""",
    },

    "interleaving-string": {
        "type": "二维DP",
        "difficulty": "中等",
        "frontend_id": "97",
        "title": "交错字符串",
        "time_complexity": "O(m × n)（<code>m=len(s1)</code>，<code>n=len(s2)</code>）",
        "space_complexity": "O(m × n)（二维 <code>dp</code>；可滚动为一维 <code>O(n)</code>）",
        "description": """<p>给定三个字符串 <code>s1</code>、<code>s2</code>、<code>s3</code>，请你帮忙验证 <code>s3</code> 是否是由 <code>s1</code> 和 <code>s2</code> <strong>交错</strong> 组成的。</p>
<p>两个字符串 <code>s</code> 和 <code>t</code> <strong>交错</strong> 的定义与过程如下，其中每个字符串都会被分割成若干 <strong>非空</strong> 子字符串：</p>
<ul>
<li><code>s = s<sub>1</sub> + s<sub>2</sub> + ... + s<sub>n</sub></code></li>
<li><code>t = t<sub>1</sub> + t<sub>2</sub> + ... + t<sub>m</sub></code></li>
<li><code>|n - m| &lt;= 1</code></li>
<li><strong>交错</strong> 是 <code>s<sub>1</sub> + t<sub>1</sub> + s<sub>2</sub> + t<sub>2</sub> + ...</code> 或者 <code>t<sub>1</sub> + s<sub>1</sub> + t<sub>2</sub> + s<sub>2</sub> + ...</code></li>
</ul>
<p>注意：<code>a + b</code> 表示字符串 <code>a</code> 和 <code>b</code> 连接。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：s1 = "aabcc", s2 = "dbbca", s3 = "aadbbcbcac"</div>
    <div class="example-output">输出：true</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：s1 = "aabcc", s2 = "dbbca", s3 = "aadbbbaccc"</div>
    <div class="example-output">输出：false</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：s1 = "", s2 = "", s3 = ""</div>
    <div class="example-output">输出：true</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>dp[i][j]</code></td><td>bool[][]</td><td><b>定义</b>：<code>s1</code> 的前 <code>i</code> 个字符与 <code>s2</code> 的前 <code>j</code> 个字符能否交错拼成 <code>s3</code> 的前 <code>i+j</code> 个字符<br><b>维护</b>：最后一步要么从 <code>s1</code> 再取一个字符，要么从 <code>s2</code> 再取一个；对应 <code>s3</code> 的第 <code>i+j</code> 个字符（下标 <code>i+j-1</code>）必须匹配<br><b>更新</b>：<code>dp[i][j] = (dp[i-1][j] &amp;&amp; s1[i-1]==s3[i+j-1]) || (dp[i][j-1] &amp;&amp; s2[j-1]==s3[i+j-1])</code>；答案 <code>dp[m][n]</code></td></tr>
    <tr><td><code>i, j</code></td><td>int</td><td><b>定义</b>：已消耗的 <code>s1</code> / <code>s2</code> 前缀长度，范围 <code>0..m</code>、<code>0..n</code><br><b>维护</b>：交错后总长度恒为 <code>i+j</code>，与 <code>s3</code> 前缀一一对应<br><b>更新</b>：双重循环 <code>i=0..m</code>、<code>j=0..n</code>；边界行 <code>j=0</code> 只走 <code>s1</code>，边界列 <code>i=0</code> 只走 <code>s2</code></td></tr>
    <tr><td><code>m, n</code></td><td>int</td><td><b>定义</b>：<code>len(s1)</code>、<code>len(s2)</code><br><b>维护</b>：若 <code>len(s3) != m+n</code> 可直接返回 <code>false</code><br><b>更新</b>：只读；<code>0 ≤ m,n ≤ 100</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力想法：递归枚举每一步从 <code>s1</code> 还是 <code>s2</code> 取下一个字符，与 <code>s3</code> 当前位比对——正确，但分支指数级，长度上百会超时。</p>
<p class="thinking-step">2. 重复在哪里？状态只取决于「已用 <code>s1</code> 前几个、已用 <code>s2</code> 前几个」，与具体交错路径无关；同一对 <code>(i,j)</code> 会被不同递归路径反复访问。</p>
<p class="thinking-step">3. 子问题定义：设 <code>dp[i][j]</code> 表示两前缀能否拼成 <code>s3</code> 的前 <code>i+j</code> 个。最后字符若来自 <code>s1</code>，需 <code>dp[i-1][j]</code> 成立且 <code>s1[i-1]==s3[i+j-1]</code>；若来自 <code>s2</code>，对称。二者取或。</p>
<p class="thinking-step">4. 手推示例 1 一角：<code>s1="aabcc"</code>、<code>s2="dbbca"</code>、<code>s3="aadbbcbcac"</code>。<code>dp[1][0]</code> 由 <code>s1[0]='a'</code> 与 <code>s3[0]='a'</code> 得真；再与 <code>s2</code> 交错延伸，最终 <code>dp[5][5]</code> 为真。</p>
<p class="thinking-step">5. 与编辑距离对比：同样是「双串 + 二维 DP」，但本题没有「删插替」代价，只有「选左串还是右串的下一个字符」且必须全匹配；边界是沿第一行/列单串匹配 <code>s3</code> 前缀。</p>""",
        "code_steps": """<p class="code-step">1. 令 <code>m,n = len(s1), len(s2)</code>；若 <code>len(s3) != m+n</code>，返回 <code>false</code></p>
<p class="code-step">2. 建 <code>(m+1)×(n+1)</code> 布尔表，<code>dp[0][0]=true</code></p>
<p class="code-step">3. 初始化第一列 <code>dp[i][0]</code>：仅 <code>s1</code> 前缀对齐 <code>s3</code> 前 <code>i</code> 位</p>
<p class="code-step">4. 初始化第一行 <code>dp[0][j]</code>：仅 <code>s2</code> 前缀对齐 <code>s3</code> 前 <code>j</code> 位</p>
<p class="code-step">5. 对 <code>i=1..m</code>、<code>j=1..n</code> 按转移式填 <code>dp[i][j]</code></p>
<p class="code-step">6. 返回 <code>dp[m][n]</code></p>""",
        "code_python": """class Solution:
    def isInterleave(self, s1: str, s2: str, s3: str) -> bool:
        m, n = len(s1), len(s2)
        if len(s3) != m + n:
            return False
        dp = [[False] * (n + 1) for _ in range(m + 1)]
        dp[0][0] = True
        for i in range(1, m + 1):
            dp[i][0] = dp[i - 1][0] and s1[i - 1] == s3[i - 1]
        for j in range(1, n + 1):
            dp[0][j] = dp[0][j - 1] and s2[j - 1] == s3[j - 1]
        for i in range(1, m + 1):
            for j in range(1, n + 1):
                dp[i][j] = (
                    dp[i - 1][j] and s1[i - 1] == s3[i + j - 1]
                ) or (
                    dp[i][j - 1] and s2[j - 1] == s3[i + j - 1]
                )
        return dp[m][n]""",
        "code_cpp": """class Solution {
public:
    bool isInterleave(string s1, string s2, string s3) {
        int m = s1.size(), n = s2.size();
        if ((int)s3.size() != m + n) return false;
        vector<vector<bool>> dp(m + 1, vector<bool>(n + 1, false));
        dp[0][0] = true;
        for (int i = 1; i <= m; ++i)
            dp[i][0] = dp[i - 1][0] && s1[i - 1] == s3[i - 1];
        for (int j = 1; j <= n; ++j)
            dp[0][j] = dp[0][j - 1] && s2[j - 1] == s3[j - 1];
        for (int i = 1; i <= m; ++i) {
            for (int j = 1; j <= n; ++j) {
                dp[i][j] = (dp[i - 1][j] && s1[i - 1] == s3[i + j - 1])
                        || (dp[i][j - 1] && s2[j - 1] == s3[i + j - 1]);
            }
        }
        return dp[m][n];
    }
};
// 时间 O(mn)，空间 O(mn)；进阶可压成 O(n) 滚动""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记长度预判：<code>len(s3) ≠ len(s1)+len(s2)</code> 时一定为 <code>false</code>，否则 <code>s3[i+j-1]</code> 会越界或漏判。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> <code>s3</code> 下标写错：交错总长为 <code>i+j</code>，当前字符是 <code>s3[i+j-1]</code>，不是 <code>s3[i-1]</code> 或 <code>s3[j-1]</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 边界只初始化 <code>dp[0][0]</code>：第一行/列表示「完全来自单串」，必须逐位与 <code>s3</code> 前缀比对，不能默认全 <code>true</code>。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：三串皆空</div>
    <code>s1="", s2="", s3="" → true</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：一为空</div>
    <code>s1="a", s2="", s3="a" → true</code>；<code>s3="b" → false</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：长度不等</div>
    <code>s1="a", s2="b", s3="a" → false</code>（总长应为 2）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：示例 2</div>
    <code>s3="aadbbbaccc" → false</code>（多一个 <code>b</code>，无法与两源串对齐）
</div>""",
    },

    "roman-to-integer": {
        "type": "数学模拟",
        "difficulty": "简单",
        "frontend_id": "13",
        "title": "罗马数字转整数",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>罗马数字包含以下七种字符：<code>I</code>、<code>V</code>、<code>X</code>、<code>L</code>、<code>C</code>、<code>D</code> 和 <code>M</code>。</p>
<table>
<thead><tr><th>字符</th><th>数值</th></tr></thead>
<tbody>
<tr><td>I</td><td>1</td></tr>
<tr><td>V</td><td>5</td></tr>
<tr><td>X</td><td>10</td></tr>
<tr><td>L</td><td>50</td></tr>
<tr><td>C</td><td>100</td></tr>
<tr><td>D</td><td>500</td></tr>
<tr><td>M</td><td>1000</td></tr>
</tbody>
</table>
<p>通常情况下，小的数字在大的数字右边；但若小的数字在大的数字左边，则表示减去该值（如 <code>IV</code>=4，<code>IX</code>=9）。该减法规则仅适用于六种情况：<code>I</code> 在 <code>V/X</code> 前、<code>X</code> 在 <code>L/C</code> 前、<code>C</code> 在 <code>D/M</code> 前。</p>
<p>给定一个罗马数字，将其转换成整数。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：s = "III"</div>
    <div class="example-output">输出：3</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：s = "IV"</div>
    <div class="example-output">输出：4</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：s = "IX"</div>
    <div class="example-output">输出：9</div>
</div>
<div class="example-block">
    <h4>示例 4</h4>
    <div class="example-input">输入：s = "LVIII"</div>
    <div class="example-output">输出：58</div>
    <div class="example-explain">L = 50，V = 5，III = 3。</div>
</div>
<div class="example-block">
    <h4>示例 5</h4>
    <div class="example-input">输入：s = "MCMXCIV"</div>
    <div class="example-output">输出：1994</div>
    <div class="example-explain">M = 1000，CM = 900，XC = 90，IV = 4。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>roman</code></td><td>dict</td><td><b>定义</b>：字符到数值的映射表（I→1, V→5, …, M→1000）<br><b>维护</b>：固定不变，覆盖全部 7 种符号<br><b>更新</b>：无需更新，查询 <code>roman[s[i]]</code> 即可</td></tr>
    <tr><td><code>ans</code></td><td>int</td><td><b>定义</b>：从左到右扫描后累计的整数值<br><b>维护</b>：每处理一个字符，按「加或减」规则更新<br><b>更新</b>：若当前字符值 &lt; 下一字符值则 <code>ans -= val</code>，否则 <code>ans += val</code></td></tr>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：当前扫描到的字符下标<br><b>维护</b>：从 0 遍历到 <code>len(s)-1</code>，每次右移一位<br><b>更新</b>：<code>i++</code>；判断减法时需偷看 <code>s[i+1]</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：把每个字符的值查表直接相加——<code>IV</code> 会变成 1+5=6，显然错了。</p>
<p class="thinking-step">2. 找重复：减法形式都是「小字符在大字符左边」，如 <code>I</code> 在 <code>V</code> 前表示 5-1=4。只需处理这 6 种特例？可以，但要写一堆 <code>if s[i:i+2] in ...</code>，冗长且难维护。</p>
<p class="thinking-step">3. 统一规则：从左到右扫，若 <code>roman[s[i]] &lt; roman[s[i+1]]</code>，说明当前位被「借走」做减法，<code>ans -= roman[s[i]]</code>；否则正常累加。这样 <code>IV</code>、<code>IX</code>、<code>CM</code> 等全部自动处理。</p>
<p class="thinking-step">4. 另一种等价写法是从右往左扫：若当前值 &lt; 已处理的右边值就减，否则加——思路相同，选一种写顺手的即可。</p>
<p class="thinking-step">5. 复杂度：字符串最长 15，一次线性扫描 O(n)，哈希表 O(1) 空间，足够高效。</p>""",
        "code_steps": """<p class="code-step">1. 建立 <code>roman</code> 字符→数值映射表</p>
<p class="code-step">2. 初始化 <code>ans = 0</code>，从左到右遍历下标 <code>i</code></p>
<p class="code-step">3. 取 <code>val = roman[s[i]]</code>；若 <code>i+1 &lt; len(s)</code> 且 <code>val &lt; roman[s[i+1]]</code>，则 <code>ans -= val</code>，否则 <code>ans += val</code></p>
<p class="code-step">4. 遍历结束返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def romanToInt(self, s: str) -> int:
        roman = {"I": 1, "V": 5, "X": 10, "L": 50,
                 "C": 100, "D": 500, "M": 1000}
        ans = 0
        for i in range(len(s)):
            val = roman[s[i]]
            # 当前位比右边小 → 减法形式（如 I 在 V 前）
            if i + 1 < len(s) and val < roman[s[i + 1]]:
                ans -= val
            else:
                ans += val
        return ans""",
        "code_cpp": """class Solution {
public:
    int romanToInt(string s) {
        unordered_map<char, int> roman = {
            {'I', 1}, {'V', 5}, {'X', 10}, {'L', 50},
            {'C', 100}, {'D', 500}, {'M', 1000}
        };
        int ans = 0;
        for (int i = 0; i < (int)s.size(); ++i) {
            int val = roman[s[i]];
            if (i + 1 < (int)s.size() && val < roman[s[i + 1]]) {
                ans -= val;
            } else {
                ans += val;
            }
        }
        return ans;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 不能对所有字符直接求和，否则 <code>IV</code> 会得到 6 而非 4。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 判断减法时要比较<b>数值</b>而非字符 ASCII（虽然本题数据下碰巧一致，但语义上应查表比较）。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 遍历时注意边界：最后一位没有「下一字符」，永远做加法。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：纯加法</div>
    <code>s = "III" → 3</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单位减法</div>
    <code>s = "IV" → 4</code>，<code>s = "IX" → 9</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：复合串</div>
    <code>s = "MCMXCIV" → 1994</code>（同时含 CM、XC、IV 三种减法形式）
</div>""",
    },

    "longest-common-prefix": {
        "type": "字符串模拟",
        "difficulty": "简单",
        "frontend_id": "14",
        "title": "最长公共前缀",
        "time_complexity": "O(S)",
        "space_complexity": "O(1)",
        "description": """<p>编写一个函数来查找字符串数组中的最长公共前缀。</p>
<p>如果不存在公共前缀，返回空字符串 <code>""</code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：strs = ["flower","flow","flight"]</div>
    <div class="example-output">输出："fl"</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：strs = ["dog","racecar","car"]</div>
    <div class="example-output">输出：""</div>
    <div class="example-explain">输入不存在公共前缀。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>prefix</code></td><td>str</td><td><b>定义</b>：当前已确认、所有已处理字符串共同拥有的前缀<br><b>维护</b>：初始为 <code>strs[0]</code>，每引入一个新串就按需缩短<br><b>更新</b>：若 <code>s</code> 不以 <code>prefix</code> 开头，则 <code>prefix = prefix[:-1]</code> 直到匹配或为空</td></tr>
    <tr><td><code>s</code></td><td>str</td><td><b>定义</b>：当前正在与 <code>prefix</code> 比对的字符串<br><b>维护</b>：按顺序遍历 <code>strs[1:]</code><br><b>更新</b>：每轮取下一个字符串；若 <code>prefix</code> 已空可提前结束</td></tr>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>（纵向扫描写法）：当前比对的字符列下标<br><b>维护</b>：从 0 开始，以 <code>strs[0][i]</code> 为基准字符<br><b>更新</b>：所有串在位置 <code>i</code> 字符一致则 <code>i++</code>，否则停止；答案为 <code>strs[0][:i]</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：枚举所有可能的前缀长度，对每个长度检查是否每个字符串都以该前缀开头——能过，但重复比较很多。</p>
<p class="thinking-step">2. 找重复：公共前缀就是「所有串开头相同的最长一段」，每多一个串，只需看当前候选前缀还能不能匹配。</p>
<p class="thinking-step">3. 横向扫描：用 <code>strs[0]</code> 当初始 <code>prefix</code>，依次与后面每个串比对；不匹配就不断砍掉 <code>prefix</code> 最后一位，直到匹配或变空。</p>
<p class="thinking-step">4. 另一种等价思路是纵向扫描：固定列下标 <code>i</code>，看所有串第 <code>i</code> 个字符是否都与 <code>strs[0][i]</code> 相同，一旦某串更短或字符不同就停。</p>
<p class="thinking-step">5. 还可排序后只比首尾串，或建字典树；本题数据规模下横向/纵向扫描 O(S)（S 为所有字符总数）最直观。</p>""",
        "code_steps": """<p class="code-step">1. 特判空数组；令 <code>prefix = strs[0]</code></p>
<p class="code-step">2. 遍历 <code>strs[1:]</code> 中每个字符串 <code>s</code></p>
<p class="code-step">3. 当 <code>prefix</code> 非空且 <code>s</code> 不以 <code>prefix</code> 开头时，<code>prefix = prefix[:-1]</code></p>
<p class="code-step">4. 若 <code>prefix</code> 已空，提前返回 <code>""</code></p>
<p class="code-step">5. 全部比对完毕，返回 <code>prefix</code></p>""",
        "code_python": """class Solution:
    def longestCommonPrefix(self, strs: List[str]) -> str:
        if not strs:
            return ""
        prefix = strs[0]          # 当前公共前缀候选
        for s in strs[1:]:
            # 不匹配就缩短前缀，直到 s 以 prefix 开头或 prefix 为空
            while prefix and not s.startswith(prefix):
                prefix = prefix[:-1]
            if not prefix:
                return ""
        return prefix""",
        "code_cpp": """class Solution {
public:
    string longestCommonPrefix(vector<string>& strs) {
        if (strs.empty()) return "";
        string prefix = strs[0];
        for (int k = 1; k < (int)strs.size(); ++k) {
            const string& s = strs[k];
            while (!prefix.empty() && s.compare(0, prefix.size(), prefix) != 0) {
                prefix.pop_back();
            }
            if (prefix.empty()) return "";
        }
        return prefix;
    }
};
// 时间 O(S)，空间 O(1)（不计输入）""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 不能用 <code>min(len(strs))</code> 直接当答案长度——还要保证每个位置字符都相同，不能只比长度。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 纵向扫描时注意某串长度不足时 <code>i</code> 会越界，应先判断 <code>i &lt; len(s)</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 空数组要返回 <code>""</code>；单元素数组应返回该元素本身（即整个字符串）。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：有公共前缀</div>
    <code>["flower","flow","flight"] → "fl"</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：无公共前缀</div>
    <code>["dog","racecar","car"] → ""</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：单元素 / 空前缀</div>
    <code>["a"] → "a"</code>；<code>["ab","a"] → "a"</code>（较短串决定上限）
</div>""",
    },

    "longest-consecutive-sequence": {
        "type": "哈希表",
        "difficulty": "中等",
        "frontend_id": "128",
        "title": "最长连续序列",
        "time_complexity": "O(n)",
        "space_complexity": "O(n)",
        "description": """<p>给定一个未排序的整数数组 <code>nums</code>，找出数字连续的最长序列（不要求序列元素在原数组中连续）的长度。</p>
<p>请你设计并实现时间复杂度为 <code>O(n)</code> 的算法解决此问题。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [100,4,200,1,3,2]</div>
    <div class="example-output">输出：4</div>
    <div class="example-explain">最长数字连续序列是 [1, 2, 3, 4]。它的长度为 4。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [0,3,7,2,5,8,4,6,0,1]</div>
    <div class="example-output">输出：9</div>
    <div class="example-explain">连续段为 0,1,2,…,8，长度为 9（重复出现的 0 只计一次）。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：nums = [1,0,1,2]</div>
    <div class="example-output">输出：3</div>
    <div class="example-explain">最长连续序列是 [0, 1, 2]。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>st</code></td><td>set&lt;int&gt;</td><td><b>定义</b>：数组中所有出现过的整数集合（去重），用于 O(1) 判断某值是否存在<br><b>维护</b>：建好后不变，扩展连续段时只读 <code>st</code><br><b>更新</b>：<code>st = set(nums)</code></td></tr>
    <tr><td><code>num</code></td><td>int</td><td><b>定义</b>：当前考察的数组元素值（可遍历 <code>st</code> 或 <code>nums</code>）<br><b>维护</b>：仅当 <code>num - 1 ∉ st</code> 时，把 <code>num</code> 当作某条连续段的起点再向右扩展<br><b>更新</b>：每轮取下一个 <code>num</code>，非起点则跳过，避免同一段重复计数</td></tr>
    <tr><td><code>cur / nxt</code></td><td>int</td><td><b>定义</b>：从起点 <code>num</code> 开始，当前段已确认的最右端值；扩展时看 <code>nxt = cur + 1</code> 是否在 <code>st</code> 中<br><b>维护</b>：段长为「从起点连续 +1 能走多远」的整数个数<br><b>更新</b>：<code>while nxt in st: cur = nxt; nxt += 1</code>，段长 <code>= cur - num + 1</code></td></tr>
    <tr><td><code>ans</code></td><td>int</td><td><b>定义</b>：目前为止见过的最长连续段长度<br><b>维护</b>：每完成一次从合法起点出发的扩展后更新<br><b>更新</b>：<code>ans = max(ans, cur - num + 1)</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：先排序，再线性扫相邻差为 1 的段——时间 O(n log n)，不满足 O(n)；且题面强调元素不必在原数组中连续，讲的是数值上的连续。</p>
<p class="thinking-step">2. 重复在哪里？若从每个数都向右数 +1、+2…，同一段会被多个起点重复扩展；例如段 [1,2,3,4] 会从 1、2、3、4 各扫一遍，浪费成 O(n²)。</p>
<p class="thinking-step">3. 关键：只有<strong>连续段的最小值</strong>才值得当起点——若 <code>num-1</code> 也在集合里，说明 <code>num</code> 不是段首，直接跳过。</p>
<p class="thinking-step">4. 用哈希集合存全部数；对每个「段首」<code>num</code>（满足 <code>num-1 ∉ st</code>）不断查 <code>num+1, num+2, …</code> 是否在 <code>st</code>，算出段长并更新答案。</p>
<p class="thinking-step">5. 均摊 O(n)：每个数最多作为段首扩展一次、作为中间元素最多被经过一次，总操作线性；并查集写法亦可行，但「只从段首扩展」更直观。</p>""",
        "code_steps": """<p class="code-step">1. <code>st = set(nums)</code>；若为空返回 0</p>
<p class="code-step">2. <code>ans = 0</code>；遍历 <code>num in st</code>（或 <code>nums</code>）</p>
<p class="code-step">3. 若 <code>num - 1 in st</code>，跳过（非连续段起点）</p>
<p class="code-step">4. 令 <code>cur = num</code>，当 <code>cur + 1 in st</code> 时 <code>cur += 1</code></p>
<p class="code-step">5. <code>ans = max(ans, cur - num + 1)</code>；遍历结束返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def longestConsecutive(self, nums: list[int]) -> int:
        st = set(nums)
        if not st:
            return 0
        ans = 0
        for num in st:
            if num - 1 in st:
                continue
            cur = num
            while cur + 1 in st:
                cur += 1
            ans = max(ans, cur - num + 1)
        return ans""",
        "code_cpp": """class Solution {
public:
    int longestConsecutive(vector<int>& nums) {
        unordered_set<int> st(nums.begin(), nums.end());
        if (st.empty()) return 0;
        int ans = 0;
        for (int num : st) {
            if (st.count(num - 1)) continue;
            int cur = num;
            while (st.count(cur + 1)) ++cur;
            ans = max(ans, cur - num + 1);
        }
        return ans;
    }
};
// 时间 O(n)，空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 未判断段首就做扩展：从每个数都向右扫会导致同一段被重复计算，最坏 O(n²)。必须先确认 <code>num-1</code> 不在集合中。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 排序后扫「数组下标相邻」：连续指数组里缺数字也算一段（如 [1,3,5] 最长为 1），不能把下标连续当成数值连续。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 重复元素：应用集合去重；多个相同值不改变最长连续段长度，但不能因此漏掉段首判断。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空数组</div>
    <code>nums = [] → 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单元素</div>
    <code>nums = [7] → 1</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：全无连续</div>
    <code>nums = [100, 4, 200, 1, 3, 2] 中孤立大数 → 同时存在长度 4 的段</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：含重复值</div>
    <code>nums = [0,3,7,2,5,8,4,6,0,1] → 9</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：负数与跨零连续</div>
    <code>nums = [-1, 0, 1, 2] → 4</code>
</div>""",
    },

    "sum-root-to-leaf-numbers": {
        "type": "树前序递归",
        "difficulty": "中等",
        "frontend_id": "129",
        "title": "求根节点到叶节点数字之和",
        "time_complexity": "O(n)",
        "space_complexity": "O(h)（递归栈深度，最坏 O(n)）",
        "description": """<p>给你一个二叉树的根节点 <code>root</code>，树中每个节点都存放有一个 <code>0</code> 到 <code>9</code> 之间的数字。</p>
<p>每条从根节点到<strong>叶节点</strong>的路径都代表一个数字：例如，路径 <code>1 → 2 → 3</code> 表示数字 <code>123</code>。计算从根节点到叶节点生成的<strong>所有数字之和</strong>。</p>
<p><strong>叶节点</strong> 是指没有子节点的节点。树中节点数目在 <code>[1, 1000]</code>，节点值 <code>0 ≤ val ≤ 9</code>，树高不超过 10。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：root = [1,2,3]</div>
    <div class="example-output">输出：25</div>
    <div class="example-explain">路径 1→2 表示 12，路径 1→3 表示 13，总和 12 + 13 = 25。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：root = [4,9,0,5,1]</div>
    <div class="example-output">输出：1026</div>
    <div class="example-explain">路径 4→9→5 = 495，4→9→1 = 491，4→0 = 40，总和 495 + 491 + 40 = 1026。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>prefix</code></td><td>int</td><td><b>定义</b>：从根沿当前 DFS 路径走到<strong>当前节点</strong>时，已拼接成的十进制数（高位在左）<br><b>维护</b>：进入节点 <code>u</code> 时执行 <code>prefix = prefix * 10 + u.val</code>，与路径上各位左移拼接一致<br><b>更新</b>：递归孩子时传入更新后的 <code>prefix</code>；回溯由递归返回自然消解，无需显式撤销</td></tr>
    <tr><td><code>node</code></td><td>TreeNode*</td><td><b>定义</b>：当前访问的节点，DFS 沿一条根到叶路径向下<br><b>维护</b>：仅当<strong>左右皆空</strong>时，才把当前 <code>prefix</code> 计入总和；中间节点只向下传参、不结算<br><b>更新</b>：先算本层 <code>prefix</code>，再递归 <code>left</code> / <code>right</code>，返回值相加得到子树贡献</td></tr>
    <tr><td><code>sumNumbers(root)</code> / <code>dfs(node, prefix)</code></td><td>int</td><td><b>定义</b>：以 <code>node</code> 为根的子树中，所有根到叶路径对应数字之和（子树内路径均共享当前已走前缀的祖先部分）<br><b>维护</b>：空节点返回 0；答案 = 本层若是叶子则加 <code>prefix</code>，否则加左右子树的 DFS 返回值<br><b>更新</b>：顶层 <code>dfs(root, 0)</code>，根前尚无数字故初始 <code>prefix = 0</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力直觉：枚举每条根到叶的路径，把节点值按顺序拼成字符串再转整数求和——正确，但字符串拼接与转换有额外开销。</p>
<p class="thinking-step">2. 重复在哪里？多条路径共享祖先前缀（例如 4→9→5 与 4→9→1 共用「49」），适合在 DFS 下行时维护<strong>一个随深度递增的整数前缀</strong>，而不是每次从根重新拼。</p>
<p class="thinking-step">3. 前序递推：到节点 <code>u</code> 时 <code>prefix = prefix * 10 + u.val</code>；若 <code>u</code> 为叶子，该路径只贡献这一个数 <code>prefix</code>；否则答案等于左右子树分别带着同一规则继续 DFS 后再相加。</p>
<p class="thinking-step">4. 与 #112 路径和的对比：那里维护「还差多少」的 <code>rem</code>；这里维护「已拼成多少」的 <code>prefix</code>，同样在<strong>叶子</strong>才结算，中间不能提前加总。</p>
<p class="thinking-step">5. 节点值 0–9、树高 ≤ 10，<code>prefix</code> 最大约 10 位，整型安全；每节点访问 O(1)，总时间 O(n)，栈深 O(h)。</p>""",
        "code_steps": """<p class="code-step">1. 定义 <code>dfs(node, prefix)</code>：若 <code>node</code> 为空返回 0</p>
<p class="code-step">2. <code>prefix = prefix * 10 + node.val</code></p>
<p class="code-step">3. 若 <code>node</code> 无左右孩子（叶子），返回 <code>prefix</code></p>
<p class="code-step">4. 否则返回 <code>dfs(left, prefix) + dfs(right, prefix)</code></p>
<p class="code-step">5. 接口：<code>return dfs(root, 0)</code></p>""",
        "code_python": """class Solution:
    def sumNumbers(self, root: TreeNode | None) -> int:
        def dfs(node: TreeNode | None, prefix: int) -> int:
            if not node:
                return 0
            prefix = prefix * 10 + node.val
            if not node.left and not node.right:
                return prefix
            return dfs(node.left, prefix) + dfs(node.right, prefix)

        return dfs(root, 0)""",
        "code_cpp": """class Solution {
public:
    int sumNumbers(TreeNode* root) {
        return dfs(root, 0);
    }

private:
    int dfs(TreeNode* node, int prefix) {
        if (!node) return 0;
        prefix = prefix * 10 + node->val;
        if (!node->left && !node->right)
            return prefix;
        return dfs(node->left, prefix) + dfs(node->right, prefix);
    }
};
// 时间 O(n)，空间 O(h)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 未到叶子就累加：只有一条边或到中间节点就把 <code>prefix</code> 加入答案，会把「前缀数字」误当成完整路径数（如只走到 1→2 就加 12，而右子树还有路径）。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 混淆「节点值之和」与「路径拼接数」：本题是十进制拼接（1→2→3 为 123），不是 <code>1+2+3=6</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 单节点树：根即为叶子，应返回 <code>root.val</code>，而非 0；空指针由题目约束一般不会出现，但 <code>dfs</code> 仍应 <code>return 0</code> 保平安。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单节点</div>
    <code>root = [5] → 5</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：官方示例 1</div>
    <code>root = [1,2,3] → 25</code>（12 + 13）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：官方示例 2</div>
    <code>root = [4,9,0,5,1] → 1026</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：路径含 0</div>
    <code>root = [4,0] → 40</code>（4→0 拼接为 40，不是 4+0）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：仅左链或仅右链</div>
    <code>root = [1,2,null,3] → 123</code>（唯一根到叶路径）
</div>""",
    },

    "surrounded-regions": {
        "type": "网格搜索",
        "difficulty": "中等",
        "frontend_id": "130",
        "title": "被围绕的区域",
        "time_complexity": "O(m·n)",
        "space_complexity": "O(m·n)（递归栈最坏）/ O(min(m,n))（BFS 队列）",
        "description": """<p>给你一个 <code>m x n</code> 的矩阵 <code>board</code>，由若干字符 <code>'X'</code> 和 <code>'O'</code> 组成，<strong>捕获</strong> 所有 <strong>被围绕的区域</strong>：</p>
<ul>
<li><strong>连接：</strong>一个单元格与水平或垂直方向上相邻的单元格连接。</li>
<li><strong>区域：</strong>连接所有 <code>'O'</code> 的单元格来形成一个区域。</li>
<li><strong>围绕：</strong>若区域中所有 <code>'O'</code> 都不在棋盘边缘，则该区域被包围，应整块由 <code>'X'</code> 围住。</li>
</ul>
<p>通过<strong>原地</strong>将矩阵中应被捕获的 <code>'O'</code> 替换为 <code>'X'</code> 完成捕获；不需要返回值。矩阵规模 <code>1 ≤ m, n ≤ 200</code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：board = [["X","X","X","X"],["X","O","O","X"],["X","X","O","X"],["X","O","X","X"]]</div>
    <div class="example-output">输出：[["X","X","X","X"],["X","X","X","X"],["X","X","X","X"],["X","O","X","X"]]</div>
    <div class="example-explain">中间三块 <code>O</code> 被 <code>X</code> 完全围住应翻成 <code>X</code>；左下角与边界相连的 <code>O</code> 区域不能捕获。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：board = [["X"]]</div>
    <div class="example-output">输出：[["X"]]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>board[r][c]</code></td><td>char</td><td><b>定义</b>：格子当前字符，<code>'X'</code> / <code>'O'</code>，搜索过程中临时用 <code>'#'</code> 标记「与边界连通、不可捕获」的 <code>O</code><br><b>维护</b>：仅会对起点为 <code>'O'</code> 的格子改值；边界 DFS 把连通的 <code>O</code> 标成 <code>'#'</code>，最终清扫把仍为 <code>'O'</code> 的翻 <code>'X'</code>、把 <code>'#'</code> 还原 <code>'O'</code><br><b>更新</b>：进入 DFS 时若为 <code>'O'</code> 先写 <code>'#'</code>；清扫阶段按字符分类一次性改写</td></tr>
    <tr><td><code>dfs(r, c)</code></td><td>void</td><td><b>定义</b>：从 <code>(r,c)</code> 出发，沿四邻域扩散，标记所有与当前「安全 <code>O</code> 分量」连通的格子<br><b>维护</b>：越界、非 <code>'O'</code> 立即返回；否则标 <code>'#'</code> 并向四方向递归<br><b>更新</b>：仅从四条边上的每个 <code>'O'</code> 启动，保证标记集合 = 与边界相接的全部 <code>O</code></td></tr>
    <tr><td><code>dirs</code></td><td>(int,int)[]</td><td><b>定义</b>：四方向偏移 <code>[(0,1),(0,-1),(1,0),(-1,0)]</code><br><b>维护</b>：常量，对角线不算连通<br><b>更新</b>：不更新</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力直觉：找出每个由 <code>O</code> 构成的连通块，若块内任一格在边界上则保留，否则整块改 <code>X</code>——正确，但要先找块、再判边界，写法繁琐。</p>
<p class="thinking-step">2. 重复在哪里？「是否被围绕」等价于「是否与棋盘边缘连通」：<strong>与边界连通的 <code>O</code> 永远不会被捕获</strong>，只有完全在内部的 <code>O</code> 才需要翻成 <code>X</code>。</p>
<p class="thinking-step">3. 正难则反：不从内部孤立块入手，而从四条边上的每个 <code>O</code> 出发做 DFS/BFS，把能到达的全部标为「安全」；这一步和 #200 岛屿数量是同一种网格淹没，只是种子点在边界上。</p>
<p class="thinking-step">4. 第二遍线性扫描：仍是 <code>O</code> 的格子必为被围块 → 改 <code>X</code>；标成安全标记（如 <code>#</code>）的还原为 <code>O</code>；本来就是 <code>X</code> 的不动。</p>
<p class="thinking-step">5. 每格最多被访问常数次，时间 O(m·n)；用临时字符代替 <code>visited</code>，额外空间主要为 DFS 栈 O(m·n) 最坏。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>board</code> 为空直接返回；记 <code>m, n</code></p>
<p class="code-step">2. 定义 <code>dfs(r,c)</code>：越界或 <code>board[r][c] != 'O'</code> 返回；否则 <code>board[r][c]='#'</code>，四方向递归</p>
<p class="code-step">3. 对四条边界上每个 <code>board[r][c]=='O'</code> 调用 <code>dfs(r,c)</code></p>
<p class="code-step">4. 双重循环每个格子：<code>O</code> → <code>X</code>，<code>#</code> → <code>O</code></p>
<p class="code-step">5. 原地修改，无返回值</p>""",
        "code_python": """class Solution:
    def solve(self, board: list[list[str]]) -> None:
        if not board or not board[0]:
            return
        m, n = len(board), len(board[0])

        def dfs(r: int, c: int) -> None:
            if r < 0 or r >= m or c < 0 or c >= n or board[r][c] != "O":
                return
            board[r][c] = "#"
            dfs(r + 1, c)
            dfs(r - 1, c)
            dfs(r, c + 1)
            dfs(r, c - 1)

        for r in range(m):
            for c in range(n):
                if (r == 0 or r == m - 1 or c == 0 or c == n - 1) and board[r][c] == "O":
                    dfs(r, c)

        for r in range(m):
            for c in range(n):
                if board[r][c] == "O":
                    board[r][c] = "X"
                elif board[r][c] == "#":
                    board[r][c] = "O"
""",
        "code_cpp": """class Solution {
    int m, n;
public:
    void solve(vector<vector<char>>& board) {
        if (board.empty() || board[0].empty()) return;
        m = board.size();
        n = board[0].size();

        for (int r = 0; r < m; ++r) {
            for (int c = 0; c < n; ++c) {
                bool on_border = (r == 0 || r == m - 1 || c == 0 || c == n - 1);
                if (on_border && board[r][c] == 'O')
                    dfs(board, r, c);
            }
        }

        for (int r = 0; r < m; ++r) {
            for (int c = 0; c < n; ++c) {
                if (board[r][c] == 'O')
                    board[r][c] = 'X';
                else if (board[r][c] == '#')
                    board[r][c] = 'O';
            }
        }
    }

private:
    void dfs(vector<vector<char>>& board, int r, int c) {
        if (r < 0 || r >= m || c < 0 || c >= n || board[r][c] != 'O')
            return;
        board[r][c] = '#';
        dfs(board, r + 1, c);
        dfs(board, r - 1, c);
        dfs(board, r, c + 1);
        dfs(board, r, c - 1);
    }
};
// 时间 O(m·n)，空间 O(m·n)（递归栈最坏）""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 正向找「被围块」容易重复造 visited 或并查集，思路绕；应牢记<strong>不可捕获 ⟺ 与边界 <code>O</code> 连通</strong>，从边界出发反标记。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 清扫时误把临时标记当 <code>X</code>：标记字符必须与普通 <code>X</code> 区分（如 <code>#</code>），最后一轮要把 <code>#</code> 还原成 <code>O</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 单行或单列棋盘：整条边都是边界，该边上所有 <code>O</code> 都会先被标安全，不会被翻成 <code>X</code>。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：官方示例 1</div>
    <code>4×4，中间被围 O 全变 X，左下 border O 保留</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：全 X</div>
    <code>board = [["X","X"],["X","X"]] → 不变</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：单行全 O</div>
    <code>board = [["O","O","O"]] → 仍全 O（均在边界）</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：1×1 为 O</div>
    <code>board = [["O"]] → [["O"]]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：内部孤岛</div>
    <code>3×3 中心 O、四周 X → 中心变 X</code>
</div>""",
    },

    "palindrome-partitioning": {
        "type": "回溯",
        "difficulty": "中等",
        "frontend_id": "131",
        "title": "分割回文串",
        "time_complexity": "O(n · 2^n)（回溯枚举切分；预计算回文表 O(n²)；|s|≤16 有上界）",
        "space_complexity": "O(n²)（回文 DP 表 + 递归栈 ≤ n，不计输出）",
        "description": """<p>给你一个字符串 <code>s</code>，请你将 <code>s</code> 分割成一些<strong>子串</strong>，使每个子串都是 <strong>回文串</strong>。返回 <code>s</code> 所有可能的分割方案。</p>
<p>子串为 <code>s</code> 中<strong>连续</strong>的一段，分割必须<strong>不重叠、按顺序覆盖整个</strong> <code>s</code>，且每段都满足回文。题目保证 <code>1 ≤ s.length ≤ 16</code>，<code>s</code> 仅由小写英文字母组成。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：s = "aab"</div>
    <div class="example-output">输出：[["a","a","b"],["aa","b"]]</div>
    <div class="example-explain">先切 <code>"a"|"a"|"b"</code>，或切 <code>"aa"|"b"</code>（<code>"aa"</code> 是回文）；<code>"a"|"ab"</code> 非法因为 <code>"ab"</code> 不是回文。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：s = "a"</div>
    <div class="example-output">输出：[["a"]]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>is_pal[i][j]</code></td><td>bool[n][n]</td><td><b>定义</b>：<code>s[i..j]</code>（含端点）是否为回文<br><b>维护</b>：预处理后全程只读，供回溯 O(1) 判段合法性<br><b>更新</b>：按区间长度递增填表：<code>s[i]==s[j]</code> 且（长度 ≤3 或 <code>is_pal[i+1][j-1]</code>）时为真</td></tr>
    <tr><td><code>path</code></td><td>list&lt;str&gt;</td><td><b>定义</b>：当前已确定的前缀切分（从左到右各段子串）<br><b>维护</b>：DFS 每选定一段回文子串就 <code>append</code>，回溯时 <code>pop</code><br><b>更新</b>：仅当 <code>start==n</code> 时，将 <code>path</code> 的副本加入 <code>ans</code></td></tr>
    <tr><td><code>start</code></td><td>int</td><td><b>定义</b>：下一段在 <code>s</code> 中的起始下标（含）<br><b>维护</b>：每成功切出一段 <code>s[start..end]</code> 后，子问题从 <code>end+1</code> 继续<br><b>更新</b>：初始为 0；枚举 <code>end</code> 从 <code>start</code> 到 <code>n-1</code>，仅当 <code>is_pal[start][end]</code> 才递归</td></tr>
    <tr><td><code>ans</code></td><td>list&lt;list&lt;str&gt;&gt;</td><td><b>定义</b>：所有合法分割方案<br><b>维护</b>：只在用完整个字符串时收集一整条 <code>path</code><br><b>更新</b>：每到达叶子（<code>start==n</code>）追加 <code>path[:]</code> 一次</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：在 <code>s</code> 的每个「缝隙」决定切或不切，共有 <code>2^{n-1}</code> 种切法，每种检查每段是否回文——思路对，但重复判断同一子串是否回文。</p>
<p class="thinking-step">2. 重复在哪里？回溯时不断问「<code>s[i..j]</code> 是不是回文？」，朴素双指针每次 O(n)，分支又多。</p>
<p class="thinking-step">3. 关键转化：按<strong>从左到右顺序</strong>切分，用 <code>start</code> 表示下一段起点；枚举本段终点 <code>end</code>，只有 <code>s[start..end]</code> 为回文才继续切后面——子问题变成「在 <code>s[end+1:]</code> 里继续找分割」，和 #93 复原 IP 是同一类「顺序切分 + 合法性剪枝」。</p>
<p class="thinking-step">4. 预计算二维表 <code>is_pal[i][j]</code>：中心扩展思想压缩成 DP，区间从小到大填，O(n²) 一次建好，回溯每层 O(1) 查表。</p>
<p class="thinking-step">5. 手推 <code>s="aab"</code>：<code>start=0</code> 可试 <code>end=0</code>（<code>"a"</code>）→ 递归得 <code>"a","b"</code> 与整条 <code>"a","a","b"</code>；<code>end=1</code> 得 <code>"aa","b"</code>；<code>end=2</code> 时 <code>"aab"</code> 非回文跳过。答案两组。<code>n≤16</code> 时搜索完全可行。</p>""",
        "code_steps": """<p class="code-step">1. 记 <code>n = len(s)</code>，建 <code>is_pal[n][n]</code>，双重循环按区间长度填表</p>
<p class="code-step">2. 初始化 <code>ans = []</code>、<code>path = []</code></p>
<p class="code-step">3. 定义 DFS <code>backtrack(start)</code>：若 <code>start == n</code>，将 <code>path[:]</code> 加入 <code>ans</code> 并返回</p>
<p class="code-step">4. 对 <code>end</code> 从 <code>start</code> 到 <code>n-1</code>：若 <code>not is_pal[start][end]</code> 跳过；否则 <code>path.append(s[start:end+1])</code>，<code>backtrack(end+1)</code>，<code>path.pop()</code></p>
<p class="code-step">5. 从 <code>backtrack(0)</code> 启动，返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def partition(self, s: str) -> list[list[str]]:
        n = len(s)
        is_pal = [[False] * n for _ in range(n)]
        for j in range(n):
            for i in range(j, -1, -1):
                if s[i] == s[j] and (j - i < 2 or is_pal[i + 1][j - 1]):
                    is_pal[i][j] = True

        ans: list[list[str]] = []
        path: list[str] = []

        def backtrack(start: int) -> None:
            if start == n:
                ans.append(path[:])
                return
            for end in range(start, n):
                if not is_pal[start][end]:
                    continue
                path.append(s[start : end + 1])
                backtrack(end + 1)
                path.pop()

        backtrack(0)
        return ans""",
        "code_cpp": """class Solution {
public:
    vector<vector<string>> partition(string s) {
        int n = s.size();
        vector<vector<bool>> isPal(n, vector<bool>(n, false));
        for (int j = 0; j < n; ++j) {
            for (int i = j; i >= 0; --i) {
                if (s[i] == s[j] && (j - i < 2 || isPal[i + 1][j - 1]))
                    isPal[i][j] = true;
            }
        }

        vector<vector<string>> ans;
        vector<string> path;

        function<void(int)> backtrack = [&](int start) {
            if (start == n) {
                ans.push_back(path);
                return;
            }
            for (int end = start; end < n; ++end) {
                if (!isPal[start][end]) continue;
                path.push_back(s.substr(start, end - start + 1));
                backtrack(end + 1);
                path.pop_back();
            }
        };

        backtrack(0);
        return ans;
    }
};
// 时间 O(n·2^n) 回溯 + O(n²) 预计算；空间 O(n²)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 收集答案时用 <code>path</code> 引用而非副本：必须 <code>ans.append(path[:])</code> 或 C++ 中在叶子层拷贝 <code>path</code>，否则后续 <code>pop</code> 会污染已存结果。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 回文判错：长度为 1、2 时条件 <code>j-i&lt;2</code> 要单独处理；不要写成 <code>is_pal[i+1][j-1]</code> 而未判边界导致越界或漏判。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 子串必须连续：不能打乱字符顺序；每段是 <code>s[start:end+1]</code>，不是任意子序列。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单字符</div>
    <code>s = "a" → [["a"]]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：示例 aab</div>
    <code>s = "aab" → [["a","a","b"],["aa","b"]]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：全书为回文</div>
    <code>s = "aaa" → 四种切分（每个缝可切可不切且每段仍回文）</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：无多字符回文段</div>
    <code>s = "abc" → [["a","b","c"]]</code>（只能逐字符切）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：较长重复</div>
    <code>s = "aaaa" → 共 8 种合法分割</code>（注意重叠枚举的是不同切点，不是同一子串重复使用）
</div>""",
    },

    "palindrome-partitioning-ii": {
        "type": "一维DP",
        "difficulty": "困难",
        "frontend_id": "132",
        "title": "分割回文串 II",
        "time_complexity": "O(n²)（预计算回文表 O(n²) + 后缀 DP 每层枚举切点 O(n²)）",
        "space_complexity": "O(n²)（回文 DP 表 + 一维 cuts 数组）",
        "description": """<p>给你一个字符串 <code>s</code>，请你将 <code>s</code> 分割成一些子串，使<strong>每个子串都是回文串</strong>。</p>
<p>返回符合要求的<strong>最少分割次数</strong>（切刀数：整串已是回文则返回 0）。</p>
<p><code>1 ≤ s.length ≤ 2000</code>，<code>s</code> 仅由小写英文字母组成。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：s = "aab"</div>
    <div class="example-output">输出：1</div>
    <div class="example-explain">一次切分：<code>"aa"|"b"</code>，两段均为回文；切成 <code>"a"|"a"|"b"</code> 需要两次，不是最少。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：s = "a"</div>
    <div class="example-output">输出：0</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：s = "ab"</div>
    <div class="example-output">输出：1</div>
    <div class="example-explain"><code>"ab"</code> 不是回文，只能 <code>"a"|"b"</code>，切一刀。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>is_pal[i][j]</code></td><td>bool[n][n]</td><td><b>定义</b>：<code>s[i..j]</code> 是否为回文<br><b>维护</b>：与 #131 相同，预计算后全程只读<br><b>更新</b>：按区间长度递增填表：<code>s[i]==s[j]</code> 且（长度 ≤2 或 <code>is_pal[i+1][j-1]</code>）</td></tr>
    <tr><td><code>cuts[i]</code></td><td>int[n]</td><td><b>定义</b>：子串 <code>s[i..n-1]</code> 切成全回文段的<strong>最少切刀数</strong><br><b>维护</b>：从右向左填；答案为 <code>cuts[0]</code><br><b>更新</b>：枚举第一段终点 <code>j</code>（<code>s[i..j]</code> 为回文）：若 <code>j==n-1</code> 则代价 0，否则 <code>1 + cuts[j+1]</code>；<code>cuts[i]</code> 取各合法 <code>j</code> 的最小值</td></tr>
    <tr><td><code>j</code></td><td>int</td><td><b>定义</b>：当前尝试的第一段回文子串的右端点下标<br><b>维护</b>：对每个起点 <code>i</code>，<code>j</code> 从 <code>i</code> 枚举到 <code>n-1</code><br><b>更新</b>：仅当 <code>is_pal[i][j]</code> 才参与松弛 <code>cuts[i]</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：像 #131 一样回溯枚举所有切法，记录切刀数取最小——正确但 <code>n≤2000</code> 时 <code>2^n</code> 完全不可行。</p>
<p class="thinking-step">2. 重复在哪里？对后缀 <code>s[i..]</code> 来说，第一刀落在哪、后面又是「后缀最小切分」同一子结构；不同切法会重复解同一 <code>s[j+1..]</code>，应记忆化而非 DFS 裸搜。</p>
<p class="thinking-step">3. 定义 <code>cuts[i]</code> = <code>s[i..n-1]</code> 的最少切刀数。枚举第一段为 <code>s[i..j]</code>（须回文）：若这一段已是整串后缀，代价 0；否则这一刀加上 <code>cuts[j+1]</code>。取最小即最优子结构。</p>
<p class="thinking-step">4. 回文判断不能每次 O(n)：复用 #131 的 <code>is_pal</code> 预处理 O(n²)，DP 再 O(n²)。手推 <code>s="aab"</code>：<code>cuts[2]=0</code>（<code>"b"</code>）；<code>cuts[1]</code> 只能 <code>"b"|"?"</code> 得 1；<code>cuts[0]</code> 试 <code>"a"|…</code> 得 2、<code>"aa"|"b"</code> 得 1 → 答案 1。</p>
<p class="thinking-step">5. 填表顺序：<code>i</code> 从 <code>n-1</code> 递减到 0，计算 <code>cuts[i]</code> 时 <code>cuts[j+1]</code>（<code>j&lt;n-1</code>）已就绪。</p>""",
        "code_steps": """<p class="code-step">1. 记 <code>n = len(s)</code>，建 <code>is_pal[n][n]</code>（与 #131 相同双重循环按长度填表）</p>
<p class="code-step">2. 初始化 <code>cuts = [0] * n</code>；<code>cuts[n-1] = 0</code>（单字符后缀无需切）</p>
<p class="code-step">3. 对 <code>i</code> 从 <code>n-2</code> 到 <code>0</code>：<code>cuts[i] = n</code>（哨兵），再枚举 <code>j</code> 从 <code>i</code> 到 <code>n-1</code></p>
<p class="code-step">4. 若 <code>not is_pal[i][j]</code> 跳过；否则 <code>cost = 0 if j == n-1 else 1 + cuts[j+1]</code>，<code>cuts[i] = min(cuts[i], cost)</code></p>
<p class="code-step">5. 返回 <code>cuts[0]</code></p>""",
        "code_python": """class Solution:
    def minCut(self, s: str) -> int:
        n = len(s)
        is_pal = [[False] * n for _ in range(n)]
        for j in range(n):
            for i in range(j, -1, -1):
                if s[i] == s[j] and (j - i < 2 or is_pal[i + 1][j - 1]):
                    is_pal[i][j] = True

        cuts = [0] * n
        for i in range(n - 2, -1, -1):
            best = n  # 少于此值即可
            for j in range(i, n):
                if not is_pal[i][j]:
                    continue
                cost = 0 if j == n - 1 else 1 + cuts[j + 1]
                best = min(best, cost)
            cuts[i] = best
        return cuts[0]""",
        "code_cpp": """class Solution {
public:
    int minCut(string s) {
        int n = s.size();
        vector<vector<bool>> isPal(n, vector<bool>(n, false));
        for (int j = 0; j < n; ++j) {
            for (int i = j; i >= 0; --i) {
                if (s[i] == s[j] && (j - i < 2 || isPal[i + 1][j - 1]))
                    isPal[i][j] = true;
            }
        }

        vector<int> cuts(n, 0);
        for (int i = n - 2; i >= 0; --i) {
            int best = n;
            for (int j = i; j < n; ++j) {
                if (!isPal[i][j]) continue;
                int cost = (j == n - 1) ? 0 : 1 + cuts[j + 1];
                best = min(best, cost);
            }
            cuts[i] = best;
        }
        return cuts[0];
    }
};
// 时间 O(n²)，空间 O(n²)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 把「段数」当「切刀数」：整串回文应返回 <code>0</code>，不是 <code>1</code>；一段后缀对应 0 刀，多段才加切刀。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> <code>j == n-1</code> 时忘记代价为 0：写成 <code>1 + cuts[n]</code> 会越界或多算一刀。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> <code>cuts[i]</code> 必须从大到小填：若从小到大，<code>cuts[j+1]</code> 可能尚未计算，子问题顺序错误。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单字符</div>
    <code>s = "a" → 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：全书回文</div>
    <code>s = "aba" → 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：示例 aab</div>
    <code>s = "aab" → 1</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：两字符无回文二字</div>
    <code>s = "ab" → 1</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：长重复</div>
    <code>s = "aaaa" → 0</code>（整串回文）；<code>s = "aaab" → 1</code>（<code>"aaa"|"b"</code>）
</div>""",
    },

    "letter-combinations-of-a-phone-number": {
        "type": "回溯",
        "difficulty": "中等",
        "frontend_id": "17",
        "title": "电话号码的字母组合",
        "time_complexity": "O(4^n · n)",
        "space_complexity": "O(n)（递归栈，不计输出）",
        "description": """<p>给定一个仅包含数字 <code>2-9</code> 的字符串，返回所有它能表示的字母组合。答案可以按 <b>任意顺序</b> 返回。</p>
<p>给出数字到字母的映射如下（与电话按键相同）。注意 1 不对应任何字母。</p>
<ul>
<li><code>2</code> → <code>abc</code></li>
<li><code>3</code> → <code>def</code></li>
<li><code>4</code> → <code>ghi</code></li>
<li><code>5</code> → <code>jkl</code></li>
<li><code>6</code> → <code>mno</code></li>
<li><code>7</code> → <code>pqrs</code></li>
<li><code>8</code> → <code>tuv</code></li>
<li><code>9</code> → <code>wxyz</code></li>
</ul>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：digits = "23"</div>
    <div class="example-output">输出：["ad","ae","af","bd","be","bf","cd","ce","cf"]</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：digits = "2"</div>
    <div class="example-output">输出：["a","b","c"]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>path</code></td><td>str / list</td><td><b>定义</b>：当前已选字母拼成的部分组合（前缀）<br><b>维护</b>：每处理一位数字，从映射中选一个字母追加到末尾<br><b>更新</b>：递归前 <code>path += ch</code>；回溯时撤销（<code>pop</code> 或切片还原）</td></tr>
    <tr><td><code>idx</code></td><td>int</td><td><b>定义</b>：当前要处理 <code>digits</code> 中的第几位（下标）<br><b>维护</b>：每选定一个字母并递归返回后，进入下一位<br><b>更新</b>：初始为 0；每轮枚举完当前位所有字母后 <code>idx++</code>（由递归参数传递）</td></tr>
    <tr><td><code>mapping</code></td><td>dict / array</td><td><b>定义</b>：数字键到对应字母串的固定映射表<br><b>维护</b>：程序启动时一次性建好，全程只读<br><b>更新</b>：不更新；用 <code>digits[idx]</code> 查表得到候选字母集合</td></tr>
    <tr><td><code>ans</code></td><td>list&lt;str&gt;</td><td><b>定义</b>：所有长度等于 <code>len(digits)</code> 的合法组合<br><b>维护</b>：当 <code>idx == len(digits)</code> 时，将当前 <code>path</code> 的副本加入<br><b>更新</b>：每到达叶子层追加一次；不在中途追加半成品</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：对每一位数字，枚举它映射里的每个字母，笛卡尔积式地拼出所有串——思路对，但要写出「逐位扩展」的结构。</p>
<p class="thinking-step">2. 重复在哪里？每多处理一位，就是在已有前缀后面接一个新字母；子问题变成「从第 idx 位开始，把剩余位数补全」。</p>
<p class="thinking-step">3. 优化成回溯：固定 <code>path</code> 表示当前前缀，<code>idx</code> 表示处理到第几位；对 <code>digits[idx]</code> 的每个候选字母递归下一层。</p>
<p class="thinking-step">4. 终止条件：<code>idx == len(digits)</code> 时 <code>path</code> 已是完整组合，加入 <code>ans</code>；否则枚举当前位字母，选、递归、撤销。</p>
<p class="thinking-step">5. 特判 <code>digits == ""</code> 应返回空列表；最多 4 位、每位最多 4 个字母，回溯深度 ≤ 4，非常安全。</p>""",
        "code_steps": """<p class="code-step">1. 建立 <code>2-9</code> 到字母串的映射表 <code>mapping</code></p>
<p class="code-step">2. 若 <code>digits</code> 为空，直接返回 <code>[]</code></p>
<p class="code-step">3. 定义 DFS <code>backtrack(idx, path)</code>：若 <code>idx == len(digits)</code>，将 <code>path</code> 加入 <code>ans</code> 并返回</p>
<p class="code-step">4. 取 <code>letters = mapping[digits[idx]]</code>，对每个字母 <code>ch</code>：追加到 <code>path</code>，递归 <code>backtrack(idx+1, path)</code>，再撤销追加</p>
<p class="code-step">5. 从 <code>backtrack(0, "")</code> 启动，返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def letterCombinations(self, digits: str) -> list[str]:
        if not digits:
            return []

        mapping = {
            "2": "abc", "3": "def", "4": "ghi", "5": "jkl",
            "6": "mno", "7": "pqrs", "8": "tuv", "9": "wxyz",
        }
        ans: list[str] = []

        def backtrack(idx: int, path: list[str]) -> None:
            if idx == len(digits):
                ans.append("".join(path))
                return
            for ch in mapping[digits[idx]]:
                path.append(ch)
                backtrack(idx + 1, path)
                path.pop()

        backtrack(0, [])
        return ans""",
        "code_cpp": """class Solution {
public:
    vector<string> letterCombinations(string digits) {
        if (digits.empty()) return {};

        static const vector<string> mapping = {
            "", "", "abc", "def", "ghi", "jkl",
            "mno", "pqrs", "tuv", "wxyz"
        };
        vector<string> ans;
        string path;

        function<void(int)> dfs = [&](int idx) {
            if (idx == (int)digits.size()) {
                ans.push_back(path);
                return;
            }
            int d = digits[idx] - '0';
            for (char ch : mapping[d]) {
                path.push_back(ch);
                dfs(idx + 1);
                path.pop_back();
            }
        };

        dfs(0);
        return ans;
    }
};
// 时间 O(4^n · n)，空间 O(n)（递归栈，不计输出）""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记空串特判：<code>digits = ""</code> 时必须返回 <code>[]</code>，不能返回 <code>[""]</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 回溯不撤销：选完字母递归后必须 <code>pop</code>，否则 <code>path</code> 会越积越长，污染兄弟分支。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 把数字当数组下标直接用：<code>'2'</code> 的 ASCII 是 50，应使用 <code>digits[idx] - '0'</code> 或映射字典查表。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空输入</div>
    <code>digits = "" → []</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单个数字</div>
    <code>digits = "2" → ["a","b","c"]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：四位全满（每位 4 字母）</div>
    <code>digits = "79" → 16 种组合（7 有 4 个字母，9 有 4 个字母）</code>
</div>""",
    },

    "4sum": {
        "type": "排序+双指针",
        "difficulty": "中等",
        "frontend_id": "18",
        "title": "四数之和",
        "time_complexity": "O(n³)",
        "space_complexity": "O(1)（不计排序）",
        "description": """<p>给你一个由 <code>n</code> 个整数组成的数组 <code>nums</code>，和一个目标值 <code>target</code>。请你找出并返回满足下述全部条件且<b>不重复</b>的四元组 <code>[nums[a], nums[b], nums[c], nums[d]]</code>（若两个四元组元素一一对应，则认为两个四元组重复）：</p>
<ul>
<li><code>0 &lt;= a, b, c, d &lt; n</code></li>
<li><code>a</code>、<code>b</code>、<code>c</code> 和 <code>d</code> <b>互不相同</b></li>
<li><code>nums[a] + nums[b] + nums[c] + nums[d] == target</code></li>
</ul>
<p>你可以按 <b>任意顺序</b> 返回答案。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [1,0,-1,0,-2,2], target = 0</div>
    <div class="example-output">输出：[[-2,-1,1,2],[-2,0,0,2],[-1,0,0,1]]</div>
    <div class="example-explain">四元组之和均为 0，且每组四个数下标互不相同；排序去重后得到上述三组不重复答案。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [2,2,2,2], target = 8</div>
    <div class="example-output">输出：[[2,2,2,2]]</div>
    <div class="example-explain">四个 2 恰好凑成 target=8，只输出一组。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：四元组中第一个固定数在排序数组中的下标（最小候选）<br><b>维护</b>：外层枚举，每轮锁定 <code>nums[i]</code> 后在内层继续找 (j,l,r)<br><b>更新</b>：<code>for i in range(n-3)</code>；若 <code>nums[i]==nums[i-1]</code> 则 continue 去重</td></tr>
    <tr><td><code>j</code></td><td>int</td><td><b>定义</b>：四元组中第二个固定数在 <code>i</code> 右侧的下标<br><b>维护</b>：在 <code>(i, n-2]</code> 区间枚举，与 <code>i</code> 一起把问题降为「两数之和 = target-nums[i]-nums[j]」<br><b>更新</b>：<code>for j in range(i+1, n-2)</code>；若 <code>j&gt;i+1</code> 且 <code>nums[j]==nums[j-1]</code> 则 continue 去重</td></tr>
    <tr><td><code>l</code></td><td>int</td><td><b>定义</b>：在 <code>j</code> 右侧区间内指向较小候选值的左指针<br><b>维护</b>：当前四数和偏小则右移，命中后跳过重复值<br><b>更新</b>：初始 <code>l=j+1</code>；<code>s&lt;target</code> 时 <code>l++</code>；命中后 while 跳过相同 <code>nums[l]</code></td></tr>
    <tr><td><code>r</code></td><td>int</td><td><b>定义</b>：在 <code>j</code> 右侧区间内指向较大候选值的右指针<br><b>维护</b>：当前四数和偏大则左移，命中后跳过重复值<br><b>更新</b>：初始 <code>r=n-1</code>；<code>s&gt;target</code> 时 <code>r--</code>；命中后 while 跳过相同 <code>nums[r]</code></td></tr>
    <tr><td><code>ans</code></td><td>list&lt;list&gt;</td><td><b>定义</b>：所有不重复的四元组答案<br><b>维护</b>：每当 <code>nums[i]+nums[j]+nums[l]+nums[r]==target</code> 时追加一组<br><b>更新</b>：命中后 <code>l、r</code> 同时内缩并各自跳过重复，避免死循环与重复答案</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先写暴力：四重循环枚举 (i,j,l,r)，判断四数之和是否等于 target——O(n⁴)，还要额外去重，肯定超时。</p>
<p class="thinking-step">2. 重复在哪里？固定前两个数 <code>nums[i]</code>、<code>nums[j]</code> 后，问题变成「在剩余数组里找两数，使四数之和等于 target」，即两数之和 = <code>target - nums[i] - nums[j]</code>。</p>
<p class="thinking-step">3. 这和 #15 三数之和一脉相承：排序后，两数之和可用双指针——和小了 <code>l++</code>，和大了 <code>r--</code>，O(n)。</p>
<p class="thinking-step">4. 整体结构：排序 → 外层固定 <code>i</code> → 中层固定 <code>j</code> → 内层双指针找 complement，复杂度 O(n³)。</p>
<p class="thinking-step">5. 去重关键：排序后 <code>i、j、l、r</code> 四个位置都要跳过与前一个相同的值；另外 C++ 里求和要用 <code>long long</code> 防溢出。</p>""",
        "code_steps": """<p class="code-step">1. 对 <code>nums</code> 升序排序；若 <code>n&lt;4</code> 直接返回空列表</p>
<p class="code-step">2. 外层 <code>for i in range(n-3)</code>，若 <code>nums[i]==nums[i-1]</code> 则跳过（i 去重）</p>
<p class="code-step">3. 中层 <code>for j in range(i+1, n-2)</code>，若 <code>nums[j]==nums[j-1]</code> 且 <code>j&gt;i+1</code> 则跳过（j 去重）</p>
<p class="code-step">4. 设 <code>l=j+1, r=n-1</code>，当 <code>l&lt;r</code> 时计算 <code>s=nums[i]+nums[j]+nums[l]+nums[r]</code></p>
<p class="code-step">5. <code>s&lt;target</code> 则 <code>l++</code>；<code>s&gt;target</code> 则 <code>r--</code>；<code>s==target</code> 则记录答案，l、r 内缩并各自跳过重复</p>
<p class="code-step">6. 返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def fourSum(self, nums: list[int], target: int) -> list[list[int]]:
        nums.sort()
        n = len(nums)
        ans = []

        for i in range(n - 3):
            # 固定第一个数，跳过重复
            if i > 0 and nums[i] == nums[i - 1]:
                continue

            for j in range(i + 1, n - 2):
                # 固定第二个数，跳过重复
                if j > i + 1 and nums[j] == nums[j - 1]:
                    continue

                l, r = j + 1, n - 1
                while l < r:
                    s = nums[i] + nums[j] + nums[l] + nums[r]
                    if s < target:
                        l += 1
                    elif s > target:
                        r -= 1
                    else:
                        ans.append([nums[i], nums[j], nums[l], nums[r]])
                        l += 1
                        r -= 1
                        while l < r and nums[l] == nums[l - 1]:
                            l += 1
                        while l < r and nums[r] == nums[r + 1]:
                            r -= 1

        return ans""",
        "code_cpp": """class Solution {
public:
    vector<vector<int>> fourSum(vector<int>& nums, int target) {
        sort(nums.begin(), nums.end());
        int n = nums.size();
        vector<vector<int>> ans;
        long long t = target;

        for (int i = 0; i < n - 3; i++) {
            // 固定第一个数，跳过重复
            if (i > 0 && nums[i] == nums[i - 1]) continue;

            for (int j = i + 1; j < n - 2; j++) {
                // 固定第二个数，跳过重复
                if (j > i + 1 && nums[j] == nums[j - 1]) continue;

                int l = j + 1, r = n - 1;
                while (l < r) {
                    long long s = (long long)nums[i] + nums[j] + nums[l] + nums[r];
                    if (s < t) l++;
                    else if (s > t) r--;
                    else {
                        ans.push_back({nums[i], nums[j], nums[l], nums[r]});
                        l++; r--;
                        while (l < r && nums[l] == nums[l - 1]) l++;
                        while (l < r && nums[r] == nums[r + 1]) r--;
                    }
                }
            }
        }
        return ans;
    }
};
// 时间 O(n³)，空间 O(1)（不计排序）""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 只做 i 去重、忘记 j 去重：第二个固定数相同会产出重复四元组，<code>j</code> 处也要 <code>continue</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> C++ 用 <code>int</code> 直接相加：四个数各可达 10⁹，和会溢出，求和应转 <code>long long</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 命中后忘记移动 <code>l、r</code>：找到一组答案后必须双指针内缩并跳过重复，否则会死循环或重复收集。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：元素不足四个</div>
    <code>nums = [1,2], target = 3 → []</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：四个相同数恰好命中</div>
    <code>nums = [2,2,2,2], target = 8 → [[2,2,2,2]]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：大量重复值</div>
    <code>nums = [1,0,-1,0,-2,2], target = 0 → 三组不重复四元组（见示例 1）</code>
</div>""",
    },

    "remove-nth-node-from-end-of-list": {
        "type": "链表指针",
        "difficulty": "中等",
        "frontend_id": "19",
        "title": "删除链表的倒数第 N 个结点",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>给你一个链表，删除链表的倒数第 <code>n</code> 个结点，并且返回链表的头结点。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：head = [1,2,3,4,5], n = 2</div>
    <div class="example-output">输出：[1,2,3,5]</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：head = [1], n = 1</div>
    <div class="example-output">输出：[]</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：head = [1,2], n = 1</div>
    <div class="example-output">输出：[1]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>dummy</code></td><td>ListNode*</td><td><b>定义</b>：哨兵头节点，<code>dummy.next = head</code><br><b>维护</b>：始终位于真实头节点之前，统一处理「删掉头节点」的边界<br><b>更新</b>：创建后不再移动，最终返回 <code>dummy.next</code></td></tr>
    <tr><td><code>fast</code></td><td>ListNode*</td><td><b>定义</b>：快指针，先向前走 <code>n</code> 步<br><b>维护</b>：与 <code>slow</code> 保持「快指针比慢指针超前 n 个节点」的间距<br><b>更新</b>：先单独走 n 步，再与 slow 同步每次 <code>fast = fast.next</code></td></tr>
    <tr><td><code>slow</code></td><td>ListNode*</td><td><b>定义</b>：慢指针，从 dummy 出发<br><b>维护</b>：当 fast 到达链表末尾时，slow 恰好停在「待删节点的前驱」<br><b>更新</b>：与 fast 同步每次 <code>slow = slow.next</code>，最后执行 <code>slow.next = slow.next.next</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先写暴力：第一遍遍历数出链表长度 <code>L</code>，第二遍找到正数第 <code>L - n</code> 个节点的前驱并删除——能过，但要扫两遍。</p>
<p class="thinking-step">2. 重复在哪里？两遍扫描本质都是在「定位待删节点的前驱」；如果能让两个指针保持固定间距 n，一遍就能同时完成定位。</p>
<p class="thinking-step">3. 快指针先走 n 步，再和慢指针同步前进：当 fast 走到最后一个节点时，slow 正好在倒数第 n+1 个节点（即待删节点的前驱）。</p>
<p class="thinking-step">4. 边界：若 n 等于链表长度，删的是头节点——没有前驱可改。加 <code>dummy</code> 哨兵后，slow 会停在 dummy，统一用 <code>slow.next = slow.next.next</code> 删除。</p>
<p class="thinking-step">5. 循环条件是 <code>while fast.next</code> 而非 <code>while fast</code>：保证 fast 停在最后一个节点，slow 才恰好落在前驱位置。</p>""",
        "code_steps": """<p class="code-step">1. 创建哨兵 <code>dummy = ListNode(0, head)</code>，<code>fast = slow = dummy</code></p>
<p class="code-step">2. 快指针先走 n 步：<code>for _ in range(n): fast = fast.next</code></p>
<p class="code-step">3. 双指针同步前进：<code>while fast.next: fast = fast.next; slow = slow.next</code></p>
<p class="code-step">4. 删除节点：<code>slow.next = slow.next.next</code></p>
<p class="code-step">5. 返回 <code>dummy.next</code>（新头节点）</p>""",
        "code_python": """# Definition for singly-linked list.
# class ListNode:
#     def __init__(self, val=0, next=None):
#         self.val = val
#         self.next = next

class Solution:
    def removeNthFromEnd(self, head: Optional[ListNode], n: int) -> Optional[ListNode]:
        dummy = ListNode(0, head)  # 哨兵，统一处理删头节点
        fast = slow = dummy

        for _ in range(n):           # 快指针先走 n 步
            fast = fast.next

        while fast.next:            # 同步前进，fast 到末尾时 slow 在前驱
            fast = fast.next
            slow = slow.next

        slow.next = slow.next.next  # 跳过待删节点
        return dummy.next""",
        "code_cpp": """class Solution {
public:
    ListNode* removeNthFromEnd(ListNode* head, int n) {
        ListNode dummy(0, head);  // 哨兵，统一处理删头节点
        ListNode* fast = &dummy;
        ListNode* slow = &dummy;

        for (int i = 0; i < n; i++)  // 快指针先走 n 步
            fast = fast->next;

        while (fast->next) {         // 同步前进，fast 到末尾时 slow 在前驱
            fast = fast->next;
            slow = slow->next;
        }

        slow->next = slow->next->next;  // 跳过待删节点
        return dummy.next;
    }
};
// 时间 O(n)，空间 O(1)
// 两遍法：先数长度 L，再走到第 L-n 个节点的前驱删除""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记 <code>dummy</code> 哨兵：当 <code>n == 链表长度</code> 时要删头节点，没有前驱可改 <code>next</code>，必须用哨兵统一处理。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 循环条件写成 <code>while fast</code>：fast 会走出链表，slow 停在错误位置；应是 <code>while fast.next</code>，让 fast 停在最后一个节点。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 快指针少走或多走一步：先走恰好 n 步（不是 n-1 也不是 n+1），间距错了 slow 就对不准前驱。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：删除头节点（n 等于链表长度）</div>
    <code>head = [1], n = 1 → []</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：删除尾节点</div>
    <code>head = [1,2], n = 1 → [1]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：单节点中间删除</div>
    <code>head = [1,2,3,4,5], n = 2 → [1,2,3,5]（删倒数第 2 个即 4）</code>
</div>""",
    },
    "valid-parentheses": {
        "type": "栈",
        "difficulty": "简单",
        "frontend_id": "20",
        "title": "有效的括号",
        "time_complexity": "O(n)",
        "space_complexity": "O(n)",
        "description": """<p>给定一个只包括 <code>'('</code>、<code>')'</code>、<code>'{'</code>、<code>'}'</code>、<code>'['</code>、<code>']'</code> 的字符串 <code>s</code>，判断字符串是否有效。</p>
<p>有效字符串需满足：</p>
<ol>
<li>左括号必须用相同类型的右括号闭合。</li>
<li>左括号必须以正确的顺序闭合。</li>
<li>每个右括号都有一个对应的相同类型的左括号。</li>
</ol>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：s = "()"</div>
    <div class="example-output">输出：true</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：s = "()[]{}"</div>
    <div class="example-output">输出：true</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：s = "(]"</div>
    <div class="example-output">输出：false</div>
</div>
<div class="example-block">
    <h4>示例 4</h4>
    <div class="example-input">输入：s = "([])"</div>
    <div class="example-output">输出：true</div>
</div>
<div class="example-block">
    <h4>示例 5</h4>
    <div class="example-input">输入：s = "([)]"</div>
    <div class="example-output">输出：false</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>stk</code></td><td>list / stack</td><td><b>定义</b>：存放尚未被匹配的左括号<br><b>维护</b>：栈底到栈顶对应「从外到内、尚未闭合」的左括号序列<br><b>更新</b>：遇左括号 <code>push</code>；遇右括号且匹配成功则 <code>pop</code>，否则直接判无效</td></tr>
    <tr><td><code>pairs</code></td><td>dict</td><td><b>定义</b>：右括号到左括号的映射（<code>')'→'('</code> 等）<br><b>维护</b>：固定不变，覆盖三种括号对<br><b>更新</b>：无需更新，用 <code>pairs[c]</code> 查期望的栈顶左括号</td></tr>
    <tr><td><code>c</code></td><td>char</td><td><b>定义</b>：当前扫描到的字符<br><b>维护</b>：从左到右依次处理每个括号<br><b>更新</b>：每轮循环取下一个字符，按左/右分支更新栈或提前返回 <code>False</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先写暴力：对每个右括号，向前找最近一个未匹配的左括号，看类型是否一致——能判断，但要反复扫描、标记已用字符，实现又慢又乱。</p>
<p class="thinking-step">2. 重复在哪里？每次匹配的都是「离当前右括号最近、且尚未闭合」的左括号——这正是后进先出（LIFO）的结构。</p>
<p class="thinking-step">3. 用栈：遇左括号压栈；遇右括号看栈顶是否是与之配对的左括号，是则弹出，否则无效。扫完后栈空才有效。</p>
<p class="thinking-step">4. 细节：右括号来时栈不能为空；类型必须严格匹配，<code>(]</code>、<code>([)]</code> 都会在匹配阶段失败。</p>
<p class="thinking-step">5. 复杂度：每个字符最多入栈出栈各一次，时间 O(n)；最坏全是左括号时栈长 O(n)。</p>""",
        "code_steps": """<p class="code-step">1. 建立右→左括号映射 <code>pairs = {')':'(', ']':'[', '}':'{'}</code></p>
<p class="code-step">2. 初始化空栈 <code>stk = []</code>，从左到右遍历每个字符 <code>c</code></p>
<p class="code-step">3. 若 <code>c</code> 是左括号（不在 pairs 的 key 中），<code>stk.append(c)</code></p>
<p class="code-step">4. 若 <code>c</code> 是右括号：栈空或 <code>stk[-1] != pairs[c]</code> 则返回 <code>False</code>，否则 <code>stk.pop()</code></p>
<p class="code-step">5. 遍历结束，返回 <code>len(stk) == 0</code></p>""",
        "code_python": """class Solution:
    def isValid(self, s: str) -> bool:
        pairs = {')': '(', ']': '[', '}': '{'}
        stk = []
        for c in s:
            if c not in pairs:          # 左括号，等待匹配
                stk.append(c)
            elif not stk or stk[-1] != pairs[c]:  # 右括号无法配对
                return False
            else:
                stk.pop()
        return not stk""",
        "code_cpp": """class Solution {
public:
    bool isValid(string s) {
        unordered_map<char, char> pairs = {
            {')', '('}, {']', '['}, {'}', '{'}
        };
        vector<char> stk;
        for (char c : s) {
            if (!pairs.count(c)) {       // 左括号，等待匹配
                stk.push_back(c);
            } else if (stk.empty() || stk.back() != pairs[c]) {
                return false;            // 右括号无法配对
            } else {
                stk.pop_back();
            }
        }
        return stk.empty();
    }
};
// 时间 O(n)，空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 右括号来时忘记检查栈空：如 <code>")"</code>、<code>"]"</code> 会直接访问空栈顶导致错误。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 只判断「栈非空」不判断类型：<code>(]</code> 栈顶是 <code>(</code> 却遇到 <code>]</code>，必须返回 <code>False</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 遍历结束后忘记检查栈是否为空：<code>"("</code>、<code>"([("</code> 等左括号未闭合应判无效。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单个左括号未闭合</div>
    <code>s = "(" → false</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单个右括号无匹配</div>
    <code>s = ")" → false</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：嵌套与交叉</div>
    <code>s = "([])" → true；s = "([)]" → false</code>
</div>""",
    },
    "valid-palindrome": {
        "type": "双指针",
        "difficulty": "简单",
        "frontend_id": "125",
        "title": "验证回文串",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>如果在将所有大写字符转换为小写字符、并移除所有非字母和非数字字符之后，短语正着读和反着读都一样。则可以认为该短语是一个 <strong>回文串</strong> 。</p>
<p>字母和数字都属于字母数字字符。</p>
<p>给你一个字符串 <code>s</code>，如果它是 <strong>回文串</strong> ，返回 <code>true</code> ；否则，返回 <code>false</code> 。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：s = "A man, a plan, a canal: Panama"</div>
    <div class="example-output">输出：true</div>
    <div class="example-explain">"amanaplanacanalpanama" 是回文串。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：s = "race a car"</div>
    <div class="example-output">输出：false</div>
    <div class="example-explain">"raceacar" 不是回文串。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：s = " "</div>
    <div class="example-output">输出：true</div>
    <div class="example-explain">移除非字母数字字符之后为空串，空串视为回文。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>l</code></td><td>int</td><td><b>定义</b>：从左侧找到的、下一个待参与比较的字母数字字符下标<br><b>维护</b>：初始 <code>0</code>；若当前字符非字母数字则右移，直到 <code>s[l]</code> 有效或 <code>l &gt;= r</code><br><b>更新</b>：一轮比较成功后 <code>l += 1</code></td></tr>
    <tr><td><code>r</code></td><td>int</td><td><b>定义</b>：从右侧找到的、下一个待参与比较的字母数字字符下标<br><b>维护</b>：初始 <code>len(s) - 1</code>；跳过非字母数字则左移<br><b>更新</b>：比较成功后 <code>r -= 1</code></td></tr>
    <tr><td><code>norm(c)</code></td><td>char</td><td><b>定义</b>：将字母数字字符统一为小写（或等价比较）后的规范形式<br><b>维护</b>：只对 <code>isalnum</code> 为真的字符调用<br><b>更新</b>：每对 <code>(l, r)</code> 比较 <code>norm(s[l])</code> 与 <code>norm(s[r])</code>，不等则立刻返回 <code>false</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先按题意预处理：过滤出所有字母数字、转小写得到字符串 <code>t</code>，再判断 <code>t == t[::-1]</code>——正确，但要额外 O(n) 空间存 <code>t</code>，长度可达 2×10⁵。</p>
<p class="thinking-step">2. 重复在哪里？回文只要求「对称位置上的有效字符」相等，标点与空格从不参与比较，不必真的删掉它们。</p>
<p class="thinking-step">3. 双指针：两端向中间走，各指针先向内跳过非字母数字，再比较小写后的字符；全部配对成功即为回文。</p>
<p class="thinking-step">4. 为什么跳过合法？当 <code>l</code> 还在 <code>r</code> 左侧时，被跳过的字符在回文意义上没有「对称搭档」，不影响已配对部分的正确性。</p>
<p class="thinking-step">5. 空有效串（如示例 3）：指针相遇或交叉前未出现不等比较，循环正常结束，返回 <code>true</code>。时间 O(n)（每字符最多被两个指针各访问一次），空间 O(1)。</p>""",
        "code_steps": """<p class="code-step">1. 令 <code>l = 0</code>，<code>r = len(s) - 1</code></p>
<p class="code-step">2. 当 <code>l &lt; r</code>：内层循环使 <code>s[l]</code> 为字母数字，否则 <code>l++</code>；同理调整 <code>r</code></p>
<p class="code-step">3. 若仍 <code>l &lt; r</code> 且 <code>tolower(s[l]) != tolower(s[r])</code>，返回 <code>false</code></p>
<p class="code-step">4. 否则 <code>l++</code>、<code>r--</code>，继续下一对</p>
<p class="code-step">5. 循环结束返回 <code>true</code></p>""",
        "code_python": """class Solution:
    def isPalindrome(self, s: str) -> bool:
        l, r = 0, len(s) - 1

        def alnum(i: int) -> bool:
            return s[i].isalnum()

        while l < r:
            while l < r and not alnum(l):
                l += 1
            while l < r and not alnum(r):
                r -= 1
            if s[l].lower() != s[r].lower():
                return False
            l += 1
            r -= 1
        return True""",
        "code_cpp": """class Solution {
public:
    bool isPalindrome(string s) {
        int l = 0, r = (int)s.size() - 1;
        while (l < r) {
            while (l < r && !isalnum(s[l])) ++l;
            while (l < r && !isalnum(s[r])) --r;
            if (tolower(s[l]) != tolower(s[r]))
                return false;
            ++l;
            --r;
        }
        return true;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 大小写：必须统一成小写（或 <code>tolower</code>）再比较，<code>'A' != 'a'</code> 若不做规范化会误判。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 跳过非法字符时也要检查 <code>l &lt; r</code>，否则指针交叉后仍访问会越界或重复比较。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 数字参与回文：<code>'0'</code>、<code>'1'</code> 等算字母数字字符，<code>isalnum</code> 为真；勿只处理字母。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：仅标点/空格</div>
    <code>s = " " 或 ",.!" → true</code>（有效字符为空）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单字符</div>
    <code>s = "a" → true；s = "0" → true</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：大小写混合</div>
    <code>s = "Aa" → true</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：首尾不对称</div>
    <code>s = "race a car" → false</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：数字回文</div>
    <code>s = "0P" → false（'0' vs 'P'）</code>
</div>""",
    },
    "word-ladder": {
        "type": "图BFS",
        "difficulty": "困难",
        "frontend_id": "127",
        "title": "单词接龙",
        "time_complexity": "O(N·L²·26)",
        "space_complexity": "O(N·L)",
        "description": """<p>字典 <code>wordList</code> 中从单词 <code>beginWord</code> 到 <code>endWord</code> 的 <strong>转换序列</strong> 是一个按下述规格形成的序列 <code>beginWord -&gt; s<sub>1</sub> -&gt; s<sub>2</sub> -&gt; ... -&gt; s<sub>k</sub></code>：</p>
<ul>
    <li>每一对相邻的单词只差一个字母。</li>
    <li>对于 <code>1 &lt;= i &lt;= k</code> 时，每个 <code>s<sub>i</sub></code> 都在 <code>wordList</code> 中。注意，<code>beginWord</code> 不需要在 <code>wordList</code> 中。</li>
    <li><code>s<sub>k</sub> == endWord</code></li>
</ul>
<p>给你两个单词 <code>beginWord</code>、<code>endWord</code> 和一个字典 <code>wordList</code>，返回从 <code>beginWord</code> 到 <code>endWord</code> 的 <strong>最短转换序列</strong> 中的 <strong>单词数目</strong>。如果不存在这样的转换序列，返回 <code>0</code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：beginWord = "hit", endWord = "cog", wordList = ["hot","dot","dog","lot","log","cog"]</div>
    <div class="example-output">输出：5</div>
    <div class="example-explain">一个最短转换序列是 "hit" -&gt; "hot" -&gt; "dot" -&gt; "dog" -&gt; "cog"，返回长度 5（含首尾）。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：beginWord = "hit", endWord = "cog", wordList = ["hot","dot","dog","lot","log"]</div>
    <div class="example-output">输出：0</div>
    <div class="example-explain"><code>endWord</code> "cog" 不在字典中，无法进行转换。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>words</code></td><td>set&lt;str&gt;</td><td><b>定义</b>：当前仍可被 BFS 扩展的字典词集（含 <code>endWord</code>，可从集合中剔除起点以去重）<br><b>维护</b>：某词首次入队时从 <code>words</code> 中移除，保证每个词最多被访问一次<br><b>更新</b>：初始化 <code>set(wordList)</code>；若 <code>endWord ∉ words</code> 直接返回 0</td></tr>
    <tr><td><code>q</code></td><td>deque</td><td><b>定义</b>：BFS 队列，元素为 <code>(当前单词 w, 当前序列长度 len)</code>，<code>len</code> 含 <code>beginWord</code><br><b>维护</b>：队头出队扩展邻居；层序写法亦可按层维护距离<br><b>更新</b>：起点 <code>(beginWord, 1)</code> 入队；发现未访问邻居 <code>nw</code> 时 <code>(nw, len+1)</code> 入队</td></tr>
    <tr><td><code>neighbors(w)</code></td><td>迭代器</td><td><b>定义</b>：与 <code>w</code> 仅差一个字母、且仍在 <code>words</code>（或词表）中的全部单词<br><b>维护</b>：逐位把 <code>w[i]</code> 换成 a–z 后查集合<br><b>更新</b>：每扩展一个 <code>w</code> 枚举全部合法 <code>nw</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：DFS 枚举所有 begin→end 的单词链，记录最短长度——分支因子大、路径指数级，且要搜完才知道最短，不可行。</p>
<p class="thinking-step">2. 重复在哪里？求「最少几步」等价于无权图上两点最短路；边权均为 1，应先按距离分层扩展，而不是深搜到底再比长短。</p>
<p class="thinking-step">3. 建模：每个单词是顶点；若两词只差一位字母且目标词在字典中，则连无向边。答案为 <code>beginWord</code> 到 <code>endWord</code> 的最短路上的<strong>顶点数</strong>（含起点）。</p>
<p class="thinking-step">4. 层序 BFS：队列维护 <code>(词, 当前序列长度)</code>；首次扩展到 <code>endWord</code> 时返回 <code>len+1</code>（或当前层数 +1），即最短单词数目。</p>
<p class="thinking-step">5. 与 #126 对比：本题只要最短长度，不必 DFS 收集全部路径；BFS 首次命中终点即可停，无需在本层全部扩展完再 DFS。</p>""",
        "code_steps": """<p class="code-step">1. <code>words = set(wordList)</code>；若 <code>endWord</code> 不在集合中，返回 <code>0</code></p>
<p class="code-step">2. 实现 <code>neighbors(w)</code>：每位替换 a–z，命中仍在 <code>words</code> 的词则 yield</p>
<p class="code-step">3. 队列入 <code>(beginWord, 1)</code>；可将 <code>beginWord</code> 从 <code>words</code> 移除（若存在）避免重复</p>
<p class="code-step">4. BFS：出队 <code>(w, d)</code>；对每个 <code>nw ∈ neighbors(w)</code>，若 <code>nw == endWord</code> 返回 <code>d+1</code>；否则从 <code>words</code> 删掉 <code>nw</code> 并 <code>(nw, d+1)</code> 入队</p>
<p class="code-step">5. 队列空仍未到达终点，返回 <code>0</code></p>""",
        "code_python": """from collections import deque

class Solution:
    def ladderLength(self, beginWord: str, endWord: str, wordList: list[str]) -> int:
        words = set(wordList)
        if endWord not in words:
            return 0
        words.discard(beginWord)

        L = len(beginWord)

        def neighbors(w: str):
            for i in range(L):
                for c in "abcdefghijklmnopqrstuvwxyz":
                    if c == w[i]:
                        continue
                    nw = w[:i] + c + w[i + 1 :]
                    if nw in words:
                        yield nw

        q = deque([(beginWord, 1)])
        while q:
            w, d = q.popleft()
            for nw in neighbors(w):
                if nw == endWord:
                    return d + 1
                words.remove(nw)
                q.append((nw, d + 1))
        return 0""",
        "code_cpp": """class Solution {
public:
    int ladderLength(string beginWord, string endWord, vector<string>& wordList) {
        unordered_set<string> words(wordList.begin(), wordList.end());
        if (!words.count(endWord)) return 0;
        words.erase(beginWord);

        int L = (int)beginWord.size();
        auto neighbors = [&](const string& w) {
            vector<string> res;
            for (int i = 0; i < L; ++i) {
                for (char c = 'a'; c <= 'z'; ++c) {
                    if (c == w[i]) continue;
                    string nw = w;
                    nw[i] = c;
                    if (words.count(nw)) res.push_back(nw);
                }
            }
            return res;
        };

        queue<pair<string, int>> q;
        q.push({beginWord, 1});
        while (!q.empty()) {
            auto [w, d] = q.front();
            q.pop();
            for (const string& nw : neighbors(w)) {
                if (nw == endWord) return d + 1;
                words.erase(nw);
                q.push({nw, d + 1});
            }
        }
        return 0;
    }
};
// 时间 O(N·L²·26)，空间 O(N·L)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 返回「边数」而非「单词数」：最短链 <code>hit→…→cog</code> 共 5 个词，应返回 5，不是 4 步变换。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 未先判断 <code>endWord</code> 是否在 <code>wordList</code>：与题意一致，不在则必须返回 0。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 邻居已在 BFS 中访问仍重复入队：应用 <code>visited</code> 或从 <code>words</code> 中删除已扩展词，否则队列爆炸、时间超限。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：终点不在字典</div>
    <code>示例 2 → 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：无法连通</div>
    <code>begin 与 end 不在同一连通分量 → 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：一步直达</div>
    <code>begin 改一位即到 end（且 end 在列表）→ 2</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：begin 恰在 wordList</div>
    <code>应从 begin 出发、勿把起点当非法中间词重复计数</code>
</div>""",
    },
    "word-ladder-ii": {
        "type": "回溯",
        "difficulty": "困难",
        "frontend_id": "126",
        "title": "单词接龙 II",
        "time_complexity": "O(N·L²·26)",
        "space_complexity": "O(N·L)",
        "description": """<p>按字典 <code>wordList</code> 完成从单词 <code>beginWord</code> 到单词 <code>endWord</code> 转化，一个表示此过程的 <strong>转换序列</strong> 是形式上像 <code>beginWord -&gt; s<sub>1</sub> -&gt; s<sub>2</sub> -&gt; ... -&gt; s<sub>k</sub></code> 这样的单词序列，并满足：</p>
<ul>
    <li>每对相邻的单词之间仅有单个字母不同。</li>
    <li>转换过程中的每个单词 <code>s<sub>i</sub></code>（<code>1 &lt;= i &lt;= k</code>）必须是字典 <code>wordList</code> 中的单词。注意，<code>beginWord</code> 不必在 <code>wordList</code> 中。</li>
    <li><code>s<sub>k</sub> == endWord</code></li>
</ul>
<p>给你 <code>beginWord</code>、<code>endWord</code> 和 <code>wordList</code>。找出并返回所有从 <code>beginWord</code> 到 <code>endWord</code> 的 <strong>最短转换序列</strong>（每条序列以单词列表形式返回）。若不存在，返回空列表。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：beginWord = "hit", endWord = "cog", wordList = ["hot","dot","dog","lot","log","cog"]</div>
    <div class="example-output">输出：[["hit","hot","dot","dog","cog"],["hit","hot","lot","log","cog"]]</div>
    <div class="example-explain">最短长度为 5，存在两条不同路径。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：beginWord = "hit", endWord = "cog", wordList = ["hot","dot","dog","lot","log"]</div>
    <div class="example-output">输出：[]</div>
    <div class="example-explain"><code>endWord</code> 不在字典中，无法完成转化。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>words</code></td><td>set&lt;str&gt;</td><td><b>定义</b>：可转换的中间单词集合（来自 <code>wordList</code>，用于 O(1) 判断某词是否在字典里）<br><b>维护</b>：建好后不变；<code>neighbors</code> 只扩展属于 <code>words</code> 的词<br><b>更新</b>：初始化 <code>set(wordList)</code>；若 <code>endWord ∉ words</code> 直接无解</td></tr>
    <tr><td><code>dist[w]</code></td><td>dict / int[]</td><td><b>定义</b>：从 <code>beginWord</code> 到 <code>w</code> 的最短转化步数（边权均为 1 的无权最短路）<br><b>维护</b>：BFS 按层扩展，每个词只记录首次到达的层号（即最短距离）<br><b>更新</b>：发现新词 <code>nw</code> 时 <code>dist[nw] = dist[w] + 1</code>；层序 BFS 在首次遇到 <code>endWord</code> 的整层结束后可停止</td></tr>
    <tr><td><code>path</code></td><td>list&lt;str&gt;</td><td><b>定义</b>：当前 DFS 已走出的单词序列（从 <code>beginWord</code> 到当前词）<br><b>维护</b>：只沿「距离 +1」的边扩展，保证路径总长等于 <code>dist[endWord]</code><br><b>更新</b>：深入 <code>path.append(nw)</code>，回溯 <code>path.pop()</code>；到达 <code>endWord</code> 时把 <code>path[:]</code> 写入答案</td></tr>
    <tr><td><code>neighbors(w)</code></td><td>迭代器</td><td><b>定义</b>：与 <code>w</code> 仅差一个字母且在 <code>words</code> 中的全部单词<br><b>维护</b>：枚举每位改 26 个字母后查集合（<code>L≤5</code> 时足够快）<br><b>更新</b>：BFS 与 DFS 共用同一套邻接生成规则</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：DFS 枚举所有 begin→end 的转化路径，再筛出最短的一批——路径数量可能指数级，且要跑完才知道最短长度，不现实。</p>
<p class="thinking-step">2. 重复在哪里？题面要的是<strong>最短</strong>序列；无权图上的最短路天然适合 BFS 分层，先确定「最少几步」，再只枚举符合该步数的路径。</p>
<p class="thinking-step">3. 建模：每个单词是点；差一位且在字典中的两词连边。求 <code>beginWord</code> 到 <code>endWord</code> 的所有最短路径。</p>
<p class="thinking-step">4. 两阶段：先用层序 BFS 填 <code>dist</code>（在首次把 <code>endWord</code> 入队的那一层处理完后即可停）；再 DFS 从 <code>beginWord</code> 出发，只走 <code>dist[nw]==dist[w]+1</code> 的边收集全部最短路径。</p>
<p class="thinking-step">5. 为什么 DFS 不会多走？若某边使距离增加超过最短层数，该分支不可能在相同步数内到达终点；与 BFS 标号一致即可保证只输出最短序列。</p>""",
        "code_steps": """<p class="code-step">1. <code>words = set(wordList)</code>；若 <code>endWord</code> 不在集合中，返回 <code>[]</code></p>
<p class="code-step">2. 实现 <code>neighbors(w)</code>：逐位替换 a–z，命中 <code>words</code> 则 yield</p>
<p class="code-step">3. 层序 BFS：<code>dist[beginWord]=0</code>，按层扩展直到本层首次发现 <code>endWord</code> 后结束该层并 break</p>
<p class="code-step">4. 若 <code>endWord</code> 不在 <code>dist</code>，返回 <code>[]</code></p>
<p class="code-step">5. DFS(<code>w, path</code>)：到 <code>endWord</code> 则记录；否则对每个 <code>nw∈neighbors(w)</code> 且 <code>dist[nw]==dist[w]+1</code> 递归，回溯 <code>pop</code></p>
<p class="code-step">6. 从 <code>[beginWord]</code> 启动 DFS，返回 <code>ans</code></p>""",
        "code_python": """from collections import deque

class Solution:
    def findLadders(self, beginWord: str, endWord: str, wordList: list[str]) -> list[list[str]]:
        words = set(wordList)
        if endWord not in words:
            return []

        L = len(beginWord)

        def neighbors(w: str):
            for i in range(L):
                for c in "abcdefghijklmnopqrstuvwxyz":
                    if c == w[i]:
                        continue
                    nw = w[:i] + c + w[i + 1 :]
                    if nw in words:
                        yield nw

        dist = {beginWord: 0}
        q = deque([beginWord])
        reached_end = False
        while q and not reached_end:
            for _ in range(len(q)):
                w = q.popleft()
                for nw in neighbors(w):
                    if nw not in dist:
                        dist[nw] = dist[w] + 1
                        if nw == endWord:
                            reached_end = True
                        q.append(nw)

        if endWord not in dist:
            return []

        ans: list[list[str]] = []

        def dfs(w: str, path: list[str]) -> None:
            if w == endWord:
                ans.append(path[:])
                return
            for nw in neighbors(w):
                if dist.get(nw) == dist[w] + 1:
                    path.append(nw)
                    dfs(nw, path)
                    path.pop()

        dfs(beginWord, [beginWord])
        return ans""",
        "code_cpp": """class Solution {
public:
    vector<vector<string>> findLadders(string beginWord, string endWord, vector<string>& wordList) {
        unordered_set<string> words(wordList.begin(), wordList.end());
        if (!words.count(endWord)) return {};

        int L = (int)beginWord.size();
        auto neighbors = [&](const string& w) {
            vector<string> res;
            for (int i = 0; i < L; ++i) {
                for (char c = 'a'; c <= 'z'; ++c) {
                    if (c == w[i]) continue;
                    string nw = w;
                    nw[i] = c;
                    if (words.count(nw)) res.push_back(nw);
                }
            }
            return res;
        };

        unordered_map<string, int> dist{{beginWord, 0}};
        queue<string> q;
        q.push(beginWord);
        bool reached_end = false;
        while (!q.empty() && !reached_end) {
            int sz = (int)q.size();
            for (int t = 0; t < sz; ++t) {
                string w = q.front();
                q.pop();
                for (const string& nw : neighbors(w)) {
                    if (!dist.count(nw)) {
                        dist[nw] = dist[w] + 1;
                        if (nw == endWord) reached_end = true;
                        q.push(nw);
                    }
                }
            }
        }
        if (!dist.count(endWord)) return {};

        vector<vector<string>> ans;
        vector<string> path{beginWord};

        function<void(const string&)> dfs = [&](const string& w) {
            if (w == endWord) {
                ans.push_back(path);
                return;
            }
            for (const string& nw : neighbors(w)) {
                if (dist.count(nw) && dist[nw] == dist[w] + 1) {
                    path.push_back(nw);
                    dfs(nw);
                    path.pop_back();
                }
            }
        };
        dfs(beginWord);
        return ans;
    }
};
// 时间 O(N·L²·26)，空间 O(N·L)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 未先判断 <code>endWord</code> 是否在字典：与官方题意一致，不在则必须返回空列表，不能指望 BFS 自行发现。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> BFS 一遇到 <code>endWord</code> 就立刻全局 <code>break</code> 而未处理完当前层：可能导致某些同层最短路上的中间词尚未入队，<code>dist</code> 不完整，DFS 漏解。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> DFS 未沿 <code>dist[nw]==dist[w]+1</code> 约束扩展：会把更长路径也收集进来，或陷入错误分支；应用 BFS 距离做「剪枝」。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：终点不在字典</div>
    <code>wordList 无 endWord → []</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：多条最短路径</div>
    <code>示例 1 的两条 5 词序列均应输出</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：无法连通</div>
    <code>begin 与 end 不在同一连通分量 → []</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：唯一最短路径</div>
    <code>只有一条链时 answers 长度为 1</code>
</div>""",
    },
    "merge-two-sorted-lists": {
        "type": "链表指针",
        "difficulty": "简单",
        "frontend_id": "21",
        "title": "合并两个有序链表",
        "time_complexity": "O(m + n)",
        "space_complexity": "O(1)",
        "description": """<p>将两个升序链表合并为一个新的 <strong>升序</strong> 链表并返回。新链表是通过拼接给定的两个链表的所有节点组成的。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：l1 = [1,2,4], l2 = [1,3,4]</div>
    <div class="example-output">输出：[1,1,2,3,4,4]</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：l1 = [], l2 = []</div>
    <div class="example-output">输出：[]</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：l1 = [], l2 = [0]</div>
    <div class="example-output">输出：[0]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>dummy</code></td><td>ListNode*</td><td><b>定义</b>：哨兵头节点，不存放有效值<br><b>维护</b>：始终位于合并结果链表的最前端，统一处理「结果为空」等边界<br><b>更新</b>：创建后不再移动，最终返回 <code>dummy.next</code></td></tr>
    <tr><td><code>curr</code></td><td>ListNode*</td><td><b>定义</b>：合并结果链表的尾指针<br><b>维护</b>：指向已拼接部分的最后一个节点，新节点总是接在 <code>curr.next</code><br><b>更新</b>：每选中一个较小节点后 <code>curr = curr.next</code>，尾指针前移</td></tr>
    <tr><td><code>l1 / l2</code></td><td>ListNode*</td><td><b>定义</b>：两条输入链表当前待比较的节点<br><b>维护</b>：各自沿 next 前进，始终指向「尚未接入结果」的最小候选<br><b>更新</b>：谁被接入结果谁就 <code>l1 = l1.next</code> 或 <code>l2 = l2.next</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先写暴力：把两条链表所有节点值收集到数组，排序后再逐个新建节点串起来——能过，但白白丢弃了「已有序」这一条件，还多用了 O(m+n) 额外空间。</p>
<p class="thinking-step">2. 重复在哪里？每次只需要在两条链表的「当前头节点」里取较小者接到结果尾部，然后该链表的指针前移——这和合并两个有序数组的双指针一模一样，只是用指针代替下标。</p>
<p class="thinking-step">3. 用哨兵 <code>dummy</code> + 尾指针 <code>curr</code>：比较 <code>l1.val</code> 与 <code>l2.val</code>，较小者挂到 <code>curr.next</code>，对应指针后移，<code>curr</code> 跟进。</p>
<p class="thinking-step">4. 当其中一条链表耗尽，另一条剩余部分已经有序，直接 <code>curr.next = l1 or l2</code> 一次性接上，无需再逐个比较。</p>
<p class="thinking-step">5. 复杂度：每个节点恰好被访问一次，时间 O(m+n)；只用到常数个指针，空间 O(1)（不计返回链表本身）。</p>""",
        "code_steps": """<p class="code-step">1. 创建哨兵 <code>dummy = ListNode(0)</code>，<code>curr = dummy</code></p>
<p class="code-step">2. 当 <code>l1</code> 和 <code>l2</code> 均非空：比较值，较小者挂到 <code>curr.next</code>，对应指针后移，<code>curr = curr.next</code></p>
<p class="code-step">3. 一条链表耗尽后，将另一条剩余部分直接接到 <code>curr.next</code></p>
<p class="code-step">4. 返回 <code>dummy.next</code>（合并后的真实头节点）</p>""",
        "code_python": """# Definition for singly-linked list.
# class ListNode:
#     def __init__(self, val=0, next=None):
#         self.val = val
#         self.next = next

class Solution:
    def mergeTwoLists(self, list1: Optional[ListNode], list2: Optional[ListNode]) -> Optional[ListNode]:
        dummy = ListNode(0)   # 哨兵，简化头节点处理
        curr = dummy          # 结果链表的尾指针
        l1, l2 = list1, list2

        while l1 and l2:
            if l1.val <= l2.val:
                curr.next = l1
                l1 = l1.next
            else:
                curr.next = l2
                l2 = l2.next
            curr = curr.next

        curr.next = l1 or l2    # 接上剩余有序段
        return dummy.next""",
        "code_cpp": """class Solution {
public:
    ListNode* mergeTwoLists(ListNode* list1, ListNode* list2) {
        ListNode dummy(0);        // 哨兵，简化头节点处理
        ListNode* curr = &dummy;  // 结果链表的尾指针

        while (list1 && list2) {
            if (list1->val <= list2->val) {
                curr->next = list1;
                list1 = list1->next;
            } else {
                curr->next = list2;
                list2 = list2->next;
            }
            curr = curr->next;
        }
        curr->next = list1 ? list1 : list2;  // 接上剩余有序段
        return dummy.next;
    }
};
// 时间 O(m+n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记移动 <code>curr</code>：只改了 <code>curr.next</code> 却不 <code>curr = curr.next</code>，会导致所有节点叠在同一位置、链表成环或断裂。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 一条链表耗尽后仍继续 while 比较：剩余段已经有序，应直接 <code>curr.next = l1 ? l1 : l2</code>，否则多余循环且可能访问空指针。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 返回 <code>dummy</code> 而非 <code>dummy.next</code>：哨兵节点不应出现在最终结果中。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：两条链表均为空</div>
    <code>l1 = [], l2 = [] → []</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：其中一条为空</div>
    <code>l1 = [], l2 = [0] → [0]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：等值节点交叉出现</div>
    <code>l1 = [1,2,4], l2 = [1,3,4] → [1,1,2,3,4,4]（相等时取 l1 即可）</code>
</div>""",
    },
    "merge-sorted-array": {
        "type": "双指针",
        "difficulty": "简单",
        "frontend_id": "88",
        "title": "合并两个有序数组",
        "time_complexity": "O(m + n)",
        "space_complexity": "O(1)",
        "description": """<p>给你两个按 <strong>非递减顺序</strong> 排列的整数数组 <code>nums1</code> 和 <code>nums2</code>，另有两个整数 <code>m</code> 和 <code>n</code>，分别表示 <code>nums1</code> 和 <code>nums2</code> 中的元素数目。</p>
<p>请你 <strong>合并</strong> <code>nums2</code> 到 <code>nums1</code> 中，使合并后的数组同样按 <strong>非递减顺序</strong> 排列。</p>
<p><strong>注意：</strong>最终，合并后数组不应由函数返回，而是存储在数组 <code>nums1</code> 中。为了应对这种情况，<code>nums1</code> 的初始长度为 <code>m + n</code>，其中前 <code>m</code> 个元素表示应合并的元素，后 <code>n</code> 个元素为 <code>0</code>，应忽略。<code>nums2</code> 的长度为 <code>n</code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums1 = [1,2,3,0,0,0], m = 3, nums2 = [2,5,6], n = 3</div>
    <div class="example-output">输出：[1,2,2,3,5,6]</div>
    <div class="example-explain">合并 [1,2,3] 与 [2,5,6]，结果就地写在 nums1 中。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums1 = [1], m = 1, nums2 = [], n = 0</div>
    <div class="example-output">输出：[1]</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：nums1 = [0], m = 0, nums2 = [1], n = 1</div>
    <div class="example-output">输出：[1]</div>
    <div class="example-explain"><code>m = 0</code> 时 nums1 有效段为空，尾部占位 0 可忽略，直接把 nums2 写入即可。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>p1</code></td><td>int</td><td><b>定义</b>：<code>nums1</code> 有效段（前 <code>m</code> 个）中「尚未写入结果」的最大下标<br><b>维护</b>：初始为 <code>m - 1</code>，随较大元素从尾部落位而左移<br><b>更新</b>：当 <code>nums1[p1]</code> 被写到 <code>write</code> 后 <code>p1 -= 1</code></td></tr>
    <tr><td><code>p2</code></td><td>int</td><td><b>定义</b>：<code>nums2</code> 中尚未合并的最大下标<br><b>维护</b>：初始为 <code>n - 1</code>，与 <code>p1</code> 比较谁更大<br><b>更新</b>：当 <code>nums2[p2]</code> 写入结果后 <code>p2 -= 1</code>；循环以 <code>p2 &gt;= 0</code> 为条件（<code>nums2</code> 全部落位即结束）</td></tr>
    <tr><td><code>write</code></td><td>int</td><td><b>定义</b>：<code>nums1</code> 中下一个应写入「当前最大元素」的下标<br><b>维护</b>：从 <code>m + n - 1</code> 向左填，保证尚未处理的尾部始终是空闲或可被覆盖的占位<br><b>更新</b>：每写入一个数后 <code>write -= 1</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先写暴力：把 <code>nums1</code> 前 <code>m</code> 个与整个 <code>nums2</code> 拷到新数组，排序后再写回 <code>nums1</code>——正确但多 O(m+n) 空间，也没利用「nums1 尾部有占位」这一条件。</p>
<p class="thinking-step">2. 重复在哪里？若从<strong>头部</strong>像合并链表一样双指针写入 <code>nums1</code>，后移元素会覆盖还没读到的值；关键约束是<strong>只能原地</strong>，且尾部 <code>n</code> 个位置本来就是空的。</p>
<p class="thinking-step">3. 倒着填：用 <code>write</code> 从 <code>m+n-1</code> 向左，每次在 <code>nums1[p1]</code> 与 <code>nums2[p2]</code> 中取较大者放到 <code>nums1[write]</code>。从尾部写不会踩到还没处理的 <code>nums1</code> 有效段（被写走的元素已经「归档」到更右侧）。</p>
<p class="thinking-step">4. 当 <code>p2 &lt; 0</code> 时 <code>nums2</code> 已全部写入；<code>nums1</code> 剩余未动的前缀本身已有序且已在正确位置，无需再移动。若 <code>p1</code> 先耗尽，则持续把 <code>nums2</code> 剩余段写入即可。</p>
<p class="thinking-step">5. 每个元素最多被比较、写入一次，时间 O(m+n)；仅用三个下标，额外空间 O(1)。</p>""",
        "code_steps": """<p class="code-step">1. <code>p1 = m - 1</code>，<code>p2 = n - 1</code>，<code>write = m + n - 1</code></p>
<p class="code-step">2. 当 <code>p2 &gt;= 0</code>：若 <code>p1 &gt;= 0</code> 且 <code>nums1[p1] &gt; nums2[p2]</code>，则 <code>nums1[write] = nums1[p1]</code> 并 <code>p1--</code>；否则 <code>nums1[write] = nums2[p2]</code> 并 <code>p2--</code>；然后 <code>write--</code></p>
<p class="code-step">3. 循环结束即完成（<code>p2</code> 耗尽时 <code>nums1</code> 左侧剩余元素已在位；无需返回值）</p>""",
        "code_python": """class Solution:
    def merge(self, nums1: list[int], m: int, nums2: list[int], n: int) -> None:
        p1, p2, write = m - 1, n - 1, m + n - 1

        while p2 >= 0:
            if p1 >= 0 and nums1[p1] > nums2[p2]:
                nums1[write] = nums1[p1]
                p1 -= 1
            else:
                nums1[write] = nums2[p2]
                p2 -= 1
            write -= 1""",
        "code_cpp": """class Solution {
public:
    void merge(vector<int>& nums1, int m, vector<int>& nums2, int n) {
        int p1 = m - 1, p2 = n - 1, write = m + n - 1;

        while (p2 >= 0) {
            if (p1 >= 0 && nums1[p1] > nums2[p2]) {
                nums1[write] = nums1[p1--];
            } else {
                nums1[write] = nums2[p2--];
            }
            --write;
        }
    }
};
// 时间 O(m+n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 从数组<strong>头部</strong>合并并原地写入：会覆盖 <code>nums1</code> 里尚未参与比较的元素，除非先整体后移 O(m) 次。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 比较时忘记 <code>p1 &gt;= 0</code>：<code>m = 0</code> 时仍访问 <code>nums1[p1]</code> 会越界；<code>p1</code> 耗尽后应只从 <code>nums2</code> 继续填。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 把 <code>nums1</code> 尾部占位 <code>0</code> 当成有效元素参与 <code>m</code> 计数——有效长度只看 <code>m</code>，不是 <code>len(nums1)</code>。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：nums2 为空</div>
    <code>nums1 = [1], m = 1, nums2 = [], n = 0 → [1]</code>（循环不进入）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：nums1 有效段为空</div>
    <code>nums1 = [0], m = 0, nums2 = [1], n = 1 → [1]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：nums1 全部大于 nums2</div>
    <code>nums1 = [4,5,6,0,0,0], m = 3, nums2 = [1,2,3], n = 3 → [1,2,3,4,5,6]</code>（先填较大者，最终左侧小段自动就位）
</div>""",
    },

    "gray-code": {
        "type": "位运算",
        "difficulty": "中等",
        "frontend_id": "89",
        "title": "格雷编码",
        "time_complexity": "O(2^n)",
        "space_complexity": "O(2^n)（输出序列，不计则 O(1)）",
        "description": """<p><strong>n 位格雷码序列</strong> 是一个由 <code>2<sup>n</sup></code> 个整数组成的序列，其中：</p>
<ul>
<li>每个整数都在范围 <code>[0, 2<sup>n</sup> - 1]</code> 内（含 <code>0</code> 和 <code>2<sup>n</sup> - 1</code>）</li>
<li>第一个整数是 <code>0</code></li>
<li>一个整数在序列中出现 <strong>不超过一次</strong></li>
<li>每对 <strong>相邻</strong> 整数的二进制表示 <strong>恰好一位不同</strong>，且</li>
<li><strong>第一个</strong> 和 <strong>最后一个</strong> 整数的二进制表示 <strong>恰好一位不同</strong></li>
</ul>
<p>给你一个整数 <code>n</code>，返回任一有效的 <strong>n 位格雷码序列</strong>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：n = 2</div>
    <div class="example-output">输出：[0,1,3,2]</div>
    <div class="example-explain">二进制为 [00,01,11,10]，相邻（含首尾）均仅一位不同；[0,2,3,1] 也是合法答案。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：n = 1</div>
    <div class="example-output">输出：[0,1]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>result</code></td><td>list&lt;int&gt;</td><td><b>定义</b>：当前已构造的格雷码前缀，长度始终为 <code>2^k</code>（<code>k</code> 为已处理位数）<br><b>维护</b>：初始为 <code>[0]</code>，表示 0 位格雷码只有 0<br><b>更新</b>：每增加一位时，在末尾追加「原序列逆序 + 最高位为 1」的镜像段</td></tr>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：当前要插入的新二进制位所在位置（从低位 0 起）<br><b>维护</b>：<code>for i in range(n)</code>，每轮把序列长度翻倍<br><b>更新</b>：每轮结束后 <code>i += 1</code>；镜像时用掩码 <code>1 &lt;&lt; i</code></td></tr>
    <tr><td><code>mask</code></td><td>int</td><td><b>定义</b>：本轮要在旧格雷码上点亮的最高位，值为 <code>1 &lt;&lt; i</code><br><b>维护</b>：与 <code>result</code> 中每个元素按位 OR，得到镜像半段<br><b>更新</b>：随 <code>i</code> 每轮重新计算</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先写暴力：用回溯枚举 <code>0..2^n-1</code> 的全排列，检查相邻与首尾是否仅一位不同——能出答案，但阶乘级搜索，<code>n=16</code> 时完全不可行。</p>
<p class="thinking-step">2. 重复在哪里？合法的格雷码有固定构造规律：<code>n</code> 位序列总可以看成「<code>n-1</code> 位序列」与它的<strong>镜像</strong>（每位最高位翻转）首尾相接，且连接处仍只差一位。</p>
<p class="thinking-step">3. 反射法：从 <code>result = [0]</code> 出发，对每一位 <code>i</code>，把 <code>result</code> 逆序遍历，把每个数 OR 上 <code>1&lt;&lt;i</code> 后追加到尾部——长度每轮 ×2，且相邻性由归纳保证。</p>
<p class="thinking-step">4. 等价公式 <code>gray(i) = i ^ (i &gt;&gt; 1)</code>：按自然序 <code>i</code> 映射即得标准格雷码；实现更短，但「为什么相邻只差一位」不如反射法直观，面试可先讲反射再提公式。</p>
<p class="thinking-step">5. 共生成 <code>2^n</code> 个数，每数 O(1) 处理，时间 O(2^n)；输出本身占 O(2^n) 空间。</p>""",
        "code_steps": """<p class="code-step">1. <code>result = [0]</code></p>
<p class="code-step">2. 对 <code>i = 0 .. n-1</code>：<code>mask = 1 &lt;&lt; i</code>，令 <code>result += [x | mask for x in reversed(result)]</code>（C++ 可对前半段逆序追加）</p>
<p class="code-step">3. 返回 <code>result</code>（长度已为 <code>2^n</code>，首项为 0）</p>""",
        "code_python": """class Solution:
    def grayCode(self, n: int) -> list[int]:
        result = [0]
        for i in range(n):
            mask = 1 << i
            result += [x | mask for x in reversed(result)]
        return result""",
        "code_cpp": """class Solution {
public:
    vector<int> grayCode(int n) {
        vector<int> result = {0};
        for (int i = 0; i < n; ++i) {
            int mask = 1 << i;
            int m = result.size();
            for (int j = m - 1; j >= 0; --j) {
                result.push_back(result[j] | mask);
            }
        }
        return result;
    }
};
// 时间 O(2^n)，空间 O(2^n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 镜像时忘记<strong>逆序</strong>追加：若按正序 OR <code>mask</code>，相邻项可能差多位，首尾也不满足格雷性质。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 把「自然二进制序」<code>0,1,2,…</code> 直接当作答案——例如 <code>n=2</code> 时 <code>[0,1,2,3]</code> 中 1 与 2 的二进制差两位。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 回溯写法未用 <code>used</code> 位集去重：同一数字出现两次会立即违反题意。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：n = 1</div>
    <code>→ [0, 1]</code>（仅两位，反射一轮后结束）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：n = 2</div>
    <code>→ [0, 1, 3, 2]</code>（与示例一致；[0,2,3,1] 等其它反射起点也合法）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：首尾相邻</div>
    <code>n = 2</code> 时末项 2（10）与首项 0（00）仅最低位不同，需单独心算验证，不能只检查中间相邻对
</div>""",
    },

    "generate-parentheses": {
        "type": "回溯",
        "difficulty": "中等",
        "frontend_id": "22",
        "title": "括号生成",
        "time_complexity": "O(4^n / √n)",
        "space_complexity": "O(n)（递归栈，不计输出）",
        "description": """<p>数字 <code>n</code> 代表生成括号的对数，请你设计一个函数，用于能够生成所有可能的并且 <strong>有效的</strong> 括号组合。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：n = 3</div>
    <div class="example-output">输出：["((()))","(()())","(())()","()(())","()()()"]</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：n = 1</div>
    <div class="example-output">输出：["()"]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>path</code></td><td>str / list</td><td><b>定义</b>：当前已拼接的括号前缀<br><b>维护</b>：每次递归尝试在末尾追加 <code>'('</code> 或 <code>')'</code><br><b>更新</b>：选左括号时追加并递归；回溯时撤销（<code>pop</code> 或切片还原）</td></tr>
    <tr><td><code>open</code></td><td>int</td><td><b>定义</b>：<code>path</code> 中已使用的左括号 <code>'('</code> 个数<br><b>维护</b>：只有 <code>open &lt; n</code> 时才允许再追加左括号<br><b>更新</b>：追加 <code>'('</code> 时 <code>open++</code>；回溯返回后恢复</td></tr>
    <tr><td><code>close</code></td><td>int</td><td><b>定义</b>：<code>path</code> 中已使用的右括号 <code>')'</code> 个数<br><b>维护</b>：只有 <code>close &lt; open</code> 时才允许追加右括号（保证任意前缀合法）<br><b>更新</b>：追加 <code>')'</code> 时 <code>close++</code>；回溯返回后恢复</td></tr>
    <tr><td><code>ans</code></td><td>list&lt;str&gt;</td><td><b>定义</b>：所有长度为 <code>2n</code> 的合法括号串<br><b>维护</b>：当 <code>len(path) == 2n</code> 时，将当前 <code>path</code> 的副本加入<br><b>更新</b>：每到达叶子层追加一次；中途不收集半成品</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：枚举所有长度为 <code>2n</code> 的 <code>'('</code>/<code>')'</code> 组合，再逐个用栈判断是否合法——思路对，但组合数高达 <code>2^{2n}</code>，大量无效串被白白生成。</p>
<p class="thinking-step">2. 重复在哪里？每多放一个括号，子问题变成「在已有前缀上继续补全剩余括号」；无效分支的共同特征是：某一时刻右括号比左括号多，或左括号已经用完却还在放左括号。</p>
<p class="thinking-step">3. 优化成回溯剪枝：用 <code>open</code>、<code>close</code> 记录已用括号数；能放 <code>'('</code> 当且仅当 <code>open &lt; n</code>，能放 <code>')'</code> 当且仅当 <code>close &lt; open</code>。</p>
<p class="thinking-step">4. 终止条件：<code>len(path) == 2n</code> 时得到一棵完整合法串，加入 <code>ans</code>；否则按「先尝试左、再尝试右」递归，每次选择后撤销。</p>
<p class="thinking-step">5. <code>n = 1</code> 只有 <code>"()"</code>；<code>n</code> 最大为 8，回溯深度 ≤ 16，剪枝后实际访问节点远少于全枚举。</p>""",
        "code_steps": """<p class="code-step">1. 初始化结果列表 <code>ans</code>，定义 DFS <code>backtrack(path, open, close)</code></p>
<p class="code-step">2. 若 <code>len(path) == 2 * n</code>，将 <code>path</code> 加入 <code>ans</code> 并返回</p>
<p class="code-step">3. 若 <code>open &lt; n</code>：追加 <code>'('</code>，递归 <code>backtrack(..., open+1, close)</code>，再撤销</p>
<p class="code-step">4. 若 <code>close &lt; open</code>：追加 <code>')'</code>，递归 <code>backtrack(..., open, close+1)</code>，再撤销</p>
<p class="code-step">5. 从 <code>backtrack([], 0, 0)</code> 启动，返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def generateParenthesis(self, n: int) -> list[str]:
        ans: list[str] = []

        def backtrack(path: list[str], open_cnt: int, close_cnt: int) -> None:
            if len(path) == 2 * n:
                ans.append("".join(path))
                return
            if open_cnt < n:
                path.append("(")
                backtrack(path, open_cnt + 1, close_cnt)
                path.pop()
            if close_cnt < open_cnt:
                path.append(")")
                backtrack(path, open_cnt, close_cnt + 1)
                path.pop()

        backtrack([], 0, 0)
        return ans""",
        "code_cpp": """class Solution {
public:
    vector<string> generateParenthesis(int n) {
        vector<string> ans;
        string path;

        function<void(int, int)> dfs = [&](int open, int close) {
            if ((int)path.size() == 2 * n) {
                ans.push_back(path);
                return;
            }
            if (open < n) {
                path.push_back('(');
                dfs(open + 1, close);
                path.pop_back();
            }
            if (close < open) {
                path.push_back(')');
                dfs(open, close + 1);
                path.pop_back();
            }
        };

        dfs(0, 0);
        return ans;
    }
};
// 时间 O(4^n / √n)，空间 O(n)（递归栈，不计输出）""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 右括号放太早：必须满足 <code>close &lt; open</code> 才能追加 <code>')'</code>，否则会出现 <code>")("</code> 这类非法前缀。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 回溯不撤销：追加括号后递归返回，必须 <code>pop</code>，否则 <code>path</code> 会污染兄弟分支。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 终止条件写错：应判断 <code>len(path) == 2*n</code>（或 <code>open == close == n</code>），不能只判断 <code>open == n</code> 就收集——那时右括号还没补全。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：n = 1</div>
    <code>n = 1 → ["()"]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：n = 2</div>
    <code>n = 2 → ["(())","()()"]</code>（共 2 种）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：n = 3</div>
    <code>n = 3 → 5 种合法串</code>（卡特兰数 C₃ = 5）
</div>""",
    },

    "merge-k-sorted-lists": {
        "type": "堆（优先队列）",
        "difficulty": "困难",
        "frontend_id": "23",
        "title": "合并 K 个升序链表",
        "time_complexity": "O(N log k)",
        "space_complexity": "O(k)（堆大小）",
        "description": """<p>给你一个链表数组，每个链表都已经按升序排列。</p>
<p>请你将所有链表合并到一个升序链表中，返回合并后的链表。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：lists = [[1,4,5],[1,3,4],[2,6]]</div>
    <div class="example-output">输出：[1,1,2,3,4,4,5,6]</div>
    <div class="example-explain">链表数组如下：
[
  1-&gt;4-&gt;5,
  1-&gt;3-&gt;4,
  2-&gt;6
]
将它们合并到一个有序链表中得到 1-&gt;1-&gt;2-&gt;3-&gt;4-&gt;4-&gt;5-&gt;6。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：lists = []</div>
    <div class="example-output">输出：[]</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：lists = [[]]</div>
    <div class="example-output">输出：[]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>dummy</code></td><td>ListNode*</td><td><b>定义</b>：哨兵头节点，不存放有效值<br><b>维护</b>：始终位于合并结果链表的最前端，统一处理「结果为空」等边界<br><b>更新</b>：创建后不再移动，最终返回 <code>dummy.next</code></td></tr>
    <tr><td><code>curr</code></td><td>ListNode*</td><td><b>定义</b>：合并结果链表的尾指针<br><b>维护</b>：指向已拼接部分的最后一个节点，新节点总是接在 <code>curr.next</code><br><b>更新</b>：每从堆中取出节点并接入后 <code>curr = curr.next</code></td></tr>
    <tr><td><code>heap</code></td><td>min-heap</td><td><b>定义</b>：存放各链表当前头节点的最小堆，堆顶始终是全局最小值<br><b>维护</b>：初始化时把每条非空链表的头节点入堆；每弹出一个节点后，若该节点还有后继则把后继入堆<br><b>更新</b>：<code>heappop</code> 取出最小节点；<code>heappush(node.next)</code> 补充下一位候选</td></tr>
    <tr><td><code>(val, i, node)</code></td><td>tuple</td><td><b>定义</b>：堆元素的排序键——节点值、链表编号、节点指针<br><b>维护</b>：值相等时用编号 <code>i</code> 打破平局，避免 Python 比较两个 <code>ListNode</code> 对象<br><b>更新</b>：每次入堆时按当前头节点的三元组构造</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：把所有节点值收集到数组里排序，再逐个新建节点串起来——能过，但完全没用「每条链表已有序」这一条件，时间 O(N log N)、额外空间 O(N)。</p>
<p class="thinking-step">2. 重复在哪里？每次只需要在 k 条链表的「当前头节点」里找全局最小者接到结果尾部，然后该链表指针前移——这和合并两个有序链表一样，只是候选从 2 个变成 k 个。</p>
<p class="thinking-step">3. 朴素做法：依次把 lists[0] 与 lists[1] 合并、再与 lists[2] 合并……复用 #21 的双指针合并，最坏时间 O(kN)（N 为总节点数），k 很大时偏慢。</p>
<p class="thinking-step">4. 优化成最小堆：把 k 个头节点放入堆，每次弹出堆顶（全局最小）接到 <code>curr.next</code>，若该节点有后继则把后继入堆——每个节点恰好入堆、出堆一次，时间 O(N log k)。</p>
<p class="thinking-step">5. 另一种 O(N log k) 是分治：两两归并像归并排序，但堆解法更直观，且 k 条链表头随时变化时堆天然适配。</p>""",
        "code_steps": """<p class="code-step">1. 创建哨兵 <code>dummy</code>，<code>curr = dummy</code>；初始化空堆 <code>heap</code></p>
<p class="code-step">2. 遍历 <code>lists</code>：对每条非空链表，将 <code>(node.val, i, node)</code> 入堆</p>
<p class="code-step">3. 当堆非空：弹出最小元 <code>(val, i, node)</code>，挂到 <code>curr.next</code>，<code>curr = curr.next</code></p>
<p class="code-step">4. 若 <code>node.next</code> 非空，将 <code>(node.next.val, i, node.next)</code> 入堆</p>
<p class="code-step">5. 返回 <code>dummy.next</code></p>""",
        "code_python": """import heapq
from typing import List, Optional

# Definition for singly-linked list.
# class ListNode:
#     def __init__(self, val=0, next=None):
#         self.val = val
#         self.next = next

class Solution:
    def mergeKLists(self, lists: List[Optional[ListNode]]) -> Optional[ListNode]:
        dummy = ListNode(0)   # 哨兵，简化头节点处理
        curr = dummy          # 结果链表的尾指针
        heap: list[tuple[int, int, ListNode]] = []

        for i, node in enumerate(lists):
            if node:
                heapq.heappush(heap, (node.val, i, node))

        while heap:
            _, i, node = heapq.heappop(heap)
            curr.next = node
            curr = curr.next
            nxt = node.next
            if nxt:
                heapq.heappush(heap, (nxt.val, i, nxt))

        return dummy.next""",
        "code_cpp": """class Solution {
public:
    ListNode* mergeKLists(vector<ListNode*>& lists) {
        auto cmp = [](ListNode* a, ListNode* b) { return a->val > b->val; };
        priority_queue<ListNode*, vector<ListNode*>, decltype(cmp)> pq(cmp);

        for (ListNode* head : lists) {
            if (head) pq.push(head);
        }

        ListNode dummy(0);
        ListNode* curr = &dummy;

        while (!pq.empty()) {
            ListNode* node = pq.top();
            pq.pop();
            curr->next = node;
            curr = curr->next;
            if (node->next) pq.push(node->next);
        }
        return dummy.next;
    }
};
// 时间 O(N log k)，空间 O(k)（堆大小）""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> Python 堆直接存 <code>ListNode</code>：值相等时会比较两个节点对象并报错——必须用 <code>(val, i, node)</code> 元组，用编号 <code>i</code> 打破平局。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记移动 <code>curr</code>：只设置 <code>curr.next</code> 却不 <code>curr = curr.next</code>，会导致节点叠在同一位置或成环。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 空链表未过滤：初始化时须跳过 <code>null</code> 头节点，否则堆中混入空指针；<code>lists = []</code> 或 <code>[[]]</code> 应直接返回空链表。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：lists 为空数组</div>
    <code>lists = [] → []</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：仅含空链表</div>
    <code>lists = [[]] → []</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：多条链表等值头节点</div>
    <code>lists = [[1,4,5],[1,3,4],[2,6]] → [1,1,2,3,4,4,5,6]</code>（堆须正确处理值相等）
</div>""",
    },

    "swap-nodes-in-pairs": {
        "type": "链表指针",
        "difficulty": "中等",
        "frontend_id": "24",
        "title": "两两交换链表中的节点",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>给你一个链表，两两交换其中相邻的节点，并返回交换后链表的头节点。你必须在不修改节点内部的值的情况下完成本题（即，只能进行节点交换）。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：head = [1,2,3,4]</div>
    <div class="example-output">输出：[2,1,4,3]</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：head = []</div>
    <div class="example-output">输出：[]</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：head = [1]</div>
    <div class="example-output">输出：[1]</div>
</div>
<div class="example-block">
    <h4>示例 4</h4>
    <div class="example-input">输入：head = [1,2,3]</div>
    <div class="example-output">输出：[2,1,3]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>dummy</code></td><td>ListNode*</td><td><b>定义</b>：哨兵头节点，<code>dummy.next = head</code><br><b>维护</b>：始终位于真实头节点之前，统一处理「第一对交换后新头节点」的边界<br><b>更新</b>：创建后不再移动，最终返回 <code>dummy.next</code></td></tr>
    <tr><td><code>prev</code></td><td>ListNode*</td><td><b>定义</b>：待交换相邻两节点的前驱指针<br><b>维护</b>：每轮交换完成后，<code>prev</code> 应停在「刚交换完的那一对」的第二个节点（即原 first）<br><b>更新</b>：交换一对后 <code>prev = first</code>，下一轮从 <code>prev.next</code> 继续</td></tr>
    <tr><td><code>first</code></td><td>ListNode*</td><td><b>定义</b>：当前待交换对中的第一个节点（<code>prev.next</code>）<br><b>维护</b>：与 <code>second</code> 构成相邻一对；交换后 <code>first</code> 成为该对的尾节点<br><b>更新</b>：每轮从 <code>prev.next</code> 读取；交换后通过 <code>prev = first</code> 进入下一对</td></tr>
    <tr><td><code>second</code></td><td>ListNode*</td><td><b>定义</b>：当前待交换对中的第二个节点（<code>first.next</code>）<br><b>维护</b>：交换后 <code>second</code> 成为该对的新头，并接到 <code>prev.next</code><br><b>更新</b>：每轮从 <code>first.next</code> 读取；若不存在则不足一对，循环结束</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：把节点值复制到数组，两两交换数组元素再重建链表——能过，但题目要求「只能进行节点交换」，且多用了 O(n) 额外空间。</p>
<p class="thinking-step">2. 重复在哪里？每次操作都是「把相邻两个节点的指针关系翻转」；下一对的前驱，恰好是「上一对交换后的尾节点」。</p>
<p class="thinking-step">3. 设前驱 <code>prev</code>、待换对 <code>first</code>、<code>second</code>：三步翻转——<code>prev.next = second</code>，<code>first.next = second.next</code>，<code>second.next = first</code>；然后 <code>prev = first</code> 处理下一对。</p>
<p class="thinking-step">4. 边界：链表为空或只有一个节点时无需交换；奇数个节点时最后一对只有 <code>first</code>，当 <code>first.next</code> 为空应直接退出。</p>
<p class="thinking-step">5. 第一对交换会改变头节点——加 <code>dummy</code> 哨兵后，<code>prev</code> 从 <code>dummy</code> 出发，与删头节点、合并链表等题同一套路。</p>""",
        "code_steps": """<p class="code-step">1. 创建哨兵 <code>dummy = ListNode(0, head)</code>，<code>prev = dummy</code></p>
<p class="code-step">2. 当 <code>prev.next</code> 与 <code>prev.next.next</code> 均非空时进入循环（保证有一对可换）</p>
<p class="code-step">3. 令 <code>first = prev.next</code>，<code>second = first.next</code></p>
<p class="code-step">4. 翻转这一对：<code>prev.next = second</code>；<code>first.next = second.next</code>；<code>second.next = first</code></p>
<p class="code-step">5. 更新 <code>prev = first</code>，继续下一对；返回 <code>dummy.next</code></p>""",
        "code_python": """# Definition for singly-linked list.
# class ListNode:
#     def __init__(self, val=0, next=None):
#         self.val = val
#         self.next = next

class Solution:
    def swapPairs(self, head: Optional[ListNode]) -> Optional[ListNode]:
        dummy = ListNode(0, head)   # 哨兵，统一处理头节点交换
        prev = dummy

        while prev.next and prev.next.next:
            first = prev.next
            second = first.next

            prev.next = second          # 前驱接到新头 second
            first.next = second.next    # first 接到后续链表
            second.next = first         # second 指向 first，完成翻转

            prev = first                # prev 移到本对尾节点，准备下一对

        return dummy.next""",
        "code_cpp": """class Solution {
public:
    ListNode* swapPairs(ListNode* head) {
        ListNode dummy(0, head);  // 哨兵，统一处理头节点交换
        ListNode* prev = &dummy;

        while (prev->next && prev->next->next) {
            ListNode* first = prev->next;
            ListNode* second = first->next;

            prev->next = second;         // 前驱接到新头 second
            first->next = second->next;  // first 接到后续链表
            second->next = first;        // second 指向 first，完成翻转

            prev = first;                // prev 移到本对尾节点，准备下一对
        }
        return dummy.next;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记 <code>dummy</code> 哨兵：第一对 <code>1↔2</code> 交换后新头是 2，没有哨兵时很难统一修改「头指针的前驱」。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 翻转顺序写错：必须先让 <code>prev.next = second</code>，再改 <code>first.next</code>，最后 <code>second.next = first</code>；若先改 <code>first.next</code> 可能丢失 <code>second</code> 的引用。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 循环后忘记 <code>prev = first</code>：否则 <code>prev</code> 仍指向已处理节点，会反复交换同一对或成环。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空链表</div>
    <code>head = [] → []</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单节点</div>
    <code>head = [1] → [1]</code>（不足一对，原样返回）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：奇数个节点</div>
    <code>head = [1,2,3] → [2,1,3]</code>（最后一对只有 3，不参与交换）
</div>""",
    },
    "reverse-nodes-in-k-group": {
        "type": "链表指针",
        "difficulty": "困难",
        "frontend_id": "25",
        "title": "K 个一组翻转链表",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>给你链表的头节点 <code>head</code>，每 <code>k</code> 个节点一组进行翻转，请你返回修改后的链表。</p>
<p><code>k</code> 是一个正整数，它的值小于或等于链表的长度。如果节点总数不是 <code>k</code> 的整数倍，那么请将最后剩余的节点保持原有顺序。</p>
<p>你不能只是单纯的改变节点内部的值，而是需要实际进行节点交换。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：head = [1,2,3,4,5], k = 2</div>
    <div class="example-output">输出：[2,1,4,3,5]</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：head = [1,2,3,4,5], k = 3</div>
    <div class="example-output">输出：[3,2,1,4,5]</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：head = [1], k = 1</div>
    <div class="example-output">输出：[1]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>dummy</code></td><td>ListNode*</td><td><b>定义</b>：哨兵头节点，<code>dummy.next = head</code><br><b>维护</b>：始终位于真实头节点之前，统一处理「第一组翻转后新头节点」的边界<br><b>更新</b>：创建后不再移动，最终返回 <code>dummy.next</code></td></tr>
    <tr><td><code>group_prev</code></td><td>ListNode*</td><td><b>定义</b>：当前待翻转 <code>k</code> 组的前驱指针<br><b>维护</b>：每组翻转完成后，<code>group_prev</code> 应停在「刚翻转完的那一组的尾节点」（即翻转前的组头）<br><b>更新</b>：翻转一组后 <code>group_prev = group_start</code>（原组头变尾），下一轮从 <code>group_prev.next</code> 继续</td></tr>
    <tr><td><code>kth</code></td><td>ListNode*</td><td><b>定义</b>：从 <code>group_prev</code> 出发向后走 <code>k</code> 步得到的节点，即当前组的尾节点<br><b>维护</b>：若 <code>kth</code> 为 <code>null</code>，说明剩余不足 <code>k</code> 个节点，整题结束<br><b>更新</b>：每轮用 <code>getKth(group_prev, k)</code> 重新计算</td></tr>
    <tr><td><code>group_next</code></td><td>ListNode*</td><td><b>定义</b>：当前组尾节点 <code>kth</code> 的下一个节点，即下一组的起点<br><b>维护</b>：翻转时作为内层反转循环的终止边界（<code>curr != group_next</code>）<br><b>更新</b>：每轮在确认 <code>kth</code> 存在后令 <code>group_next = kth.next</code></td></tr>
    <tr><td><code>prev / curr</code></td><td>ListNode*</td><td><b>定义</b>：组内局部反转的双指针，<code>prev</code> 初始为 <code>group_next</code>，<code>curr</code> 初始为 <code>group_prev.next</code><br><b>维护</b>：标准单链表反转：保存 <code>tmp = curr.next</code>，<code>curr.next = prev</code>，前移 <code>prev</code> 与 <code>curr</code><br><b>更新</b>：当 <code>curr == group_next</code> 时本组反转完成；此时 <code>kth</code> 成为新组头，<code>group_start</code> 成为新组尾</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：把节点值复制到数组，按每 <code>k</code> 个一组反转数组片段再重建链表——能过，但题目要求「实际进行节点交换」，且多用了 O(n) 额外空间。</p>
<p class="thinking-step">2. 重复在哪里？#24 两两交换是 <code>k=2</code> 的特例；核心仍是「确定一组边界 → 局部反转 → 把反转后的组接回主链 → 前驱移到本组尾节点」。</p>
<p class="thinking-step">3. 难点是边界：剩余节点不足 <code>k</code> 个时不翻转。因此每轮先从 <code>group_prev</code> 走 <code>k</code> 步找 <code>kth</code>；找不到就直接结束。</p>
<p class="thinking-step">4. 找到 <code>kth</code> 后，在 <code>[group_prev.next, kth]</code> 闭区间内做标准链表反转，反转边界是 <code>group_next = kth.next</code>。反转完把 <code>group_prev.next</code> 指向新头 <code>kth</code>，再令 <code>group_prev = 原组头</code> 处理下一组。</p>
<p class="thinking-step">5. 第一组翻转会改变头节点——加 <code>dummy</code> 哨兵后，<code>group_prev</code> 从 <code>dummy</code> 出发，与 #24、合并链表等题同一套路；整体时间 O(n)，每个节点最多被访问常数次。</p>""",
        "code_steps": """<p class="code-step">1. 创建哨兵 <code>dummy = ListNode(0, head)</code>，<code>group_prev = dummy</code></p>
<p class="code-step">2. 循环：调用 <code>getKth(group_prev, k)</code> 找当前组尾 <code>kth</code>；若为 <code>null</code> 则剩余不足 <code>k</code> 个，跳出循环</p>
<p class="code-step">3. 记录 <code>group_next = kth.next</code>，<code>group_start = group_prev.next</code>（翻转后将变成本组尾）</p>
<p class="code-step">4. 在 <code>[group_start, kth]</code> 内局部反转：<code>prev = group_next</code>，<code>curr = group_start</code>，标准三指针翻转直到 <code>curr == group_next</code></p>
<p class="code-step">5. 接回主链：<code>group_prev.next = kth</code>（新组头），<code>group_prev = group_start</code>（新组尾作下轮前驱）；返回 <code>dummy.next</code></p>""",
        "code_python": """# Definition for singly-linked list.
# class ListNode:
#     def __init__(self, val=0, next=None):
#         self.val = val
#         self.next = next

class Solution:
    def reverseKGroup(self, head: Optional[ListNode], k: int) -> Optional[ListNode]:
        dummy = ListNode(0, head)   # 哨兵，统一处理头节点变化
        group_prev = dummy

        while True:
            kth = self.getKth(group_prev, k)
            if not kth:
                break

            group_next = kth.next
            group_start = group_prev.next

            # 在 [group_start, kth] 内局部反转，边界为 group_next
            prev, curr = group_next, group_start
            while curr != group_next:
                tmp = curr.next
                curr.next = prev
                prev = curr
                curr = tmp

            group_prev.next = kth          # 前驱接到翻转后的新头
            group_prev = group_start       # 原组头变尾，作为下一组前驱

        return dummy.next

    def getKth(self, curr: ListNode, k: int) -> Optional[ListNode]:
        while curr and k > 0:
            curr = curr.next
            k -= 1
        return curr""",
        "code_cpp": """class Solution {
public:
    ListNode* reverseKGroup(ListNode* head, int k) {
        ListNode dummy(0, head);  // 哨兵，统一处理头节点变化
        ListNode* group_prev = &dummy;

        while (true) {
            ListNode* kth = getKth(group_prev, k);
            if (!kth) break;

            ListNode* group_next = kth->next;
            ListNode* group_start = group_prev->next;

            // 在 [group_start, kth] 内局部反转，边界为 group_next
            ListNode* prev = group_next;
            ListNode* curr = group_start;
            while (curr != group_next) {
                ListNode* tmp = curr->next;
                curr->next = prev;
                prev = curr;
                curr = tmp;
            }

            group_prev->next = kth;       // 前驱接到翻转后的新头
            group_prev = group_start;     // 原组头变尾，作为下一组前驱
        }
        return dummy.next;
    }

private:
    ListNode* getKth(ListNode* curr, int k) {
        while (curr && k > 0) {
            curr = curr->next;
            k--;
        }
        return curr;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记先检查剩余是否足 <code>k</code> 个：不足时应保持原顺序直接结束，不能强行翻转。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 局部反转边界写错：<code>prev</code> 应初始化为 <code>group_next</code>（不是 <code>null</code>），否则翻转后无法与后续链表正确衔接。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 翻转后忘记更新 <code>group_prev</code>：应移到原组头（现组尾），否则下一轮会从已翻转区域重复操作或断链。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：k = 1</div>
    <code>head = [1,2,3], k = 1 → [1,2,3]</code>（每组 1 个，等价于不翻转）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：节点数恰为 k 的倍数</div>
    <code>head = [1,2,3,4], k = 2 → [2,1,4,3]</code>（全部参与翻转）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：尾部不足 k 个</div>
    <code>head = [1,2,3,4,5], k = 3 → [3,2,1,4,5]</code>（最后 4、5 保持原序）
</div>""",
    },

    "remove-duplicates-from-sorted-array": {
        "type": "双指针",
        "difficulty": "简单",
        "frontend_id": "26",
        "title": "删除有序数组中的重复项",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>给你一个 <strong>非严格递增排列</strong> 的数组 <code>nums</code>，请你<strong>原地</strong>删除重复出现的元素，使每个元素 <strong>只出现一次</strong>，返回删除后数组的新长度。元素的 <strong>相对顺序</strong> 应该保持 <strong>一致</strong>。</p>
<p>考虑 <code>nums</code> 的唯一元素的数量为 <code>k</code>。去重后，返回唯一元素的数量 <code>k</code>。<code>nums</code> 的前 <code>k</code> 个元素应包含排序后的唯一数字，下标 <code>k - 1</code> 之后的剩余元素可以忽略。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [1,1,2]</div>
    <div class="example-output">输出：2, nums = [1,2,_]</div>
    <div class="example-explain">函数应返回新长度 2，原数组前两个元素被修改为 1, 2。不需要考虑超出新长度后面的元素。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [0,0,1,1,1,2,2,3,3,4]</div>
    <div class="example-output">输出：5, nums = [0,1,2,3,4,_,_,_,_,_]</div>
    <div class="example-explain">函数应返回新长度 5，原数组前五个元素被修改为 0, 1, 2, 3, 4。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>slow</code></td><td>int</td><td><b>定义</b>：已写入去重结果区的<b>最后一个</b>唯一元素下标，即 <code>nums[0..slow]</code> 为当前已确认的唯一前缀<br><b>维护</b>：初始 <code>slow = 0</code>（第一个元素天然唯一）；每发现新值时先 <code>slow++</code> 再写入<br><b>更新</b>：当 <code>nums[fast] != nums[slow]</code> 时，<code>slow += 1; nums[slow] = nums[fast]</code></td></tr>
    <tr><td><code>fast</code></td><td>int</td><td><b>定义</b>：扫描指针，从 <code>1</code> 到 <code>n-1</code> 遍历整个数组<br><b>维护</b>：每次只与 <code>nums[slow]</code> 比较（有序数组下重复项必相邻，无需回看更早位置）<br><b>更新</b>：每轮循环末尾 <code>fast++</code>，直到遍历完所有元素</td></tr>
    <tr><td><code>k</code>（返回值）</td><td>int</td><td><b>定义</b>：去重后唯一元素个数<br><b>维护</b>：等于 <code>slow + 1</code>（下标从 0 起，长度 = 最后下标 + 1）<br><b>更新</b>：循环结束后直接返回，无需额外计数器</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：开一个新数组 <code>res</code>，从左到右扫 <code>nums</code>，遇到与 <code>res</code> 末尾不同的就 <code>append</code>——逻辑对，但用了 O(n) 额外空间，题目要求原地修改。</p>
<p class="thinking-step">2. 重复在哪里？数组已排序，相同元素一定挨在一起。去重时只需关心「当前已写入的最后一个唯一值」，不必与前面所有元素逐一比较。</p>
<p class="thinking-step">3. 双指针：用 <code>slow</code> 标记「去重结果区」的末尾，用 <code>fast</code> 从 <code>1</code> 开始扫描。若 <code>nums[fast] != nums[slow]</code>，说明遇到新唯一值，扩展结果区并写入。</p>
<p class="thinking-step">4. 为什么只比 <code>nums[slow]</code>？有序性保证：若 <code>nums[fast]</code> 与 <code>nums[slow]</code> 相等，则 <code>nums[fast]</code> 一定是重复；若不等，则 <code>nums[fast]</code> 一定大于 <code>nums[slow]</code>，是新唯一值。</p>
<p class="thinking-step">5. 最终 <code>nums[0..slow]</code> 即为去重结果，返回 <code>slow + 1</code>。每个元素最多被访问一次，时间 O(n)，仅用两个下标，空间 O(1)。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>nums</code> 为空，直接返回 0；否则令 <code>slow = 0</code>（<code>nums[0]</code> 作为第一个唯一元素）</p>
<p class="code-step">2. <code>for fast in range(1, len(nums))</code>：若 <code>nums[fast] != nums[slow]</code>，则 <code>slow += 1</code>，<code>nums[slow] = nums[fast]</code></p>
<p class="code-step">3. 循环结束，<code>nums[0..slow]</code> 为去重后的唯一前缀</p>
<p class="code-step">4. 返回 <code>slow + 1</code> 作为唯一元素个数 <code>k</code></p>""",
        "code_python": """class Solution:
    def removeDuplicates(self, nums: List[int]) -> int:
        if not nums:
            return 0

        slow = 0  # nums[0..slow] 为当前已确认的唯一前缀
        for fast in range(1, len(nums)):
            if nums[fast] != nums[slow]:
                slow += 1
                nums[slow] = nums[fast]

        return slow + 1""",
        "code_cpp": """class Solution {
public:
    int removeDuplicates(vector<int>& nums) {
        if (nums.empty()) return 0;

        int slow = 0;  // nums[0..slow] 为当前已确认的唯一前缀
        for (int fast = 1; fast < nums.size(); fast++) {
            if (nums[fast] != nums[slow]) {
                slow++;
                nums[slow] = nums[fast];
            }
        }
        return slow + 1;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 返回值是 <code>slow + 1</code> 而不是 <code>slow</code>：下标从 0 开始，长度 = 最后下标 + 1。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 写入顺序错误：应先 <code>slow++</code> 再赋值 <code>nums[slow] = nums[fast]</code>，否则会覆盖尚未保留的唯一元素。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> <code>fast</code> 应从 1 开始而非 0：<code>nums[0]</code> 已作为初始唯一元素，从 0 开始会把自己与自己比较，逻辑冗余且易错。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单元素</div>
    <code>nums = [1] → 1, nums = [1]</code>（无需去重，直接返回 1）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：全部相同</div>
    <code>nums = [2,2,2,2] → 1, nums = [2,_,_,_]</code>（<code>fast</code> 扫完无新值，<code>slow</code> 始终为 0）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：无重复</div>
    <code>nums = [1,2,3,4] → 4, nums = [1,2,3,4]</code>（每个元素都被写入，<code>slow</code> 最终为 3）
</div>""",
    },

    "remove-duplicates-from-sorted-array-ii": {
        "type": "双指针",
        "difficulty": "中等",
        "frontend_id": "80",
        "title": "删除有序数组中的重复项 II",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>给你一个有序数组 <code>nums</code>，请你<strong>原地</strong>删除重复出现的元素，使得出现次数超过两次的元素<strong>只出现两次</strong>，返回删除后数组的新长度。</p>
<p>不要使用额外的数组空间，你必须在<strong>原地</strong>修改输入数组并在使用 O(1) 额外空间的条件下完成。</p>
<p>请注意，输入数组是以<strong>「引用」</strong>方式传递的：函数返回的长度 <code>k</code> 表示 <code>nums</code> 的前 <code>k</code> 个元素为修改后的有效结果，超出部分可忽略。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [1,1,1,2,2,3]</div>
    <div class="example-output">输出：5, nums = [1,1,2,2,3]</div>
    <div class="example-explain">函数应返回新长度 5，原数组前五个元素被修改为 1, 1, 2, 2, 3。不需要考虑超出新长度后面的元素。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [0,0,1,1,1,1,2,3,3]</div>
    <div class="example-output">输出：7, nums = [0,0,1,1,2,3,3]</div>
    <div class="example-explain">函数应返回新长度 7，原数组前七个元素被修改为 0, 0, 1, 1, 2, 3, 3。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>slow</code></td><td>int</td><td><b>定义</b>：下一个待写入位置的下标，也是当前已保留元素个数；<code>nums[0..slow-1]</code> 为「每个值最多出现 2 次」的有效前缀<br><b>维护</b>：初始可视为空前缀，扫描时按需扩展；前两个位置无条件保留（任意值最多出现两次，前两位不可能超限）<br><b>更新</b>：当判定 <code>nums[fast]</code> 可写入时，执行 <code>nums[slow] = nums[fast]; slow++</code></td></tr>
    <tr><td><code>fast</code></td><td>int</td><td><b>定义</b>：从左到右扫描原数组的读指针<br><b>维护</b>：每轮用 <code>nums[fast]</code> 与结果区中「倒数第二个」元素比较，判断是否还能再保留一份相同值<br><b>更新</b>：每轮循环末尾 <code>fast++</code>，直到遍历完整个数组</td></tr>
    <tr><td><code>nums[slow-2]</code>（比较锚点）</td><td>int</td><td><b>定义</b>：当 <code>slow ≥ 2</code> 时，有效前缀里「同一数值已出现次数是否已达 2」的判据：若 <code>nums[fast] == nums[slow-2]</code>，则再写入会形成第 3 个连续相同值<br><b>维护</b>：有序数组下，相同值在结果前缀中必然相邻，故看倒数第二个即可代表「该值已保留了几份」<br><b>更新</b>：仅用于条件 <code>slow &lt; 2 or nums[fast] != nums[slow-2]</code>，不单独维护变量</td></tr>
    <tr><td><code>k</code>（返回值）</td><td>int</td><td><b>定义</b>：去重（限 2 次）后的有效长度<br><b>维护</b>：等于扫描结束后的 <code>slow</code><br><b>更新</b>：循环结束后直接返回 <code>slow</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力想法：用哈希表统计每个数出现次数，再开新数组按序填入、每个数最多写两次——正确但 O(n) 额外空间，不符合原地 O(1) 要求。</p>
<p class="thinking-step">2. 和 #26「每个数只留一次」的关系：本题是「每个数最多留两次」。#26 用 <code>nums[fast] != nums[slow]</code> 判断新值；这里需要判断「当前值是否还能再写一次」。</p>
<p class="thinking-step">3. 有序性：相同数字在数组中连续。若结果前缀 <code>nums[0..slow-1]</code> 里某值已出现 2 次，则这 2 次一定占据末尾两个位置，且与即将扫描的 <code>nums[fast]</code> 相等时，<code>nums[slow-2]</code> 必然等于 <code>nums[fast]</code>。</p>
<p class="thinking-step">4. 写入条件：前两个位置直接写（<code>slow &lt; 2</code>）；否则仅当 <code>nums[fast] != nums[slow-2]</code> 时写入——等价于「该值在前缀里还不到 2 次，或 <code>nums[fast]</code> 是更大的新值」。</p>
<p class="thinking-step">5. 一遍扫描，每个下标常数工作，返回 <code>slow</code>。与 #26 同属写指针 + 读指针，只是判等对象从 <code>nums[slow]</code> 换成 <code>nums[slow-2]</code>。</p>""",
        "code_steps": """<p class="code-step">1. 令 <code>slow = 0</code>，<code>for fast in range(len(nums))</code> 扫描每个元素</p>
<p class="code-step">2. 若 <code>slow &lt; 2</code> 或 <code>nums[fast] != nums[slow - 2]</code>，说明允许保留 <code>nums[fast]</code>：执行 <code>nums[slow] = nums[fast]</code>，<code>slow += 1</code></p>
<p class="code-step">3. 否则跳过 <code>nums[fast]</code>（该值在前缀中已有 2 份）</p>
<p class="code-step">4. 扫描结束，<code>nums[0..slow-1]</code> 为符合题意的数组，返回 <code>slow</code></p>""",
        "code_python": """class Solution:
    def removeDuplicates(self, nums: List[int]) -> int:
        slow = 0  # nums[0..slow-1] 为每个值最多出现 2 次的前缀
        for fast in range(len(nums)):
            if slow < 2 or nums[fast] != nums[slow - 2]:
                nums[slow] = nums[fast]
                slow += 1
        return slow""",
        "code_cpp": """class Solution {
public:
    int removeDuplicates(vector<int>& nums) {
        int slow = 0;  // nums[0..slow-1] 为每个值最多出现 2 次的前缀
        for (int fast = 0; fast < nums.size(); fast++) {
            if (slow < 2 || nums[fast] != nums[slow - 2]) {
                nums[slow] = nums[fast];
                slow++;
            }
        }
        return slow;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 误用 #26 的条件 <code>nums[fast] != nums[slow]</code>：那样每个数只保留 1 次，与「最多 2 次」不符。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 比较下标写成 <code>nums[slow-1]</code>：只保证与紧邻前一个不同，仍可能写入第 3 个相同值（如 <code>1,1,1</code> 时会错误保留三个 1）。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 返回值写成 <code>slow - 1</code> 或 <code>slow + 1</code>：本题 <code>slow</code> 本身就是已写入元素个数，应直接返回 <code>slow</code>（与 #26 的 <code>slow+1</code> 不同，因 #26 的 <code>slow</code> 是最后下标而非长度）。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：长度 ≤ 2</div>
    <code>nums = [1] → 1；nums = [1,2] → 2</code>（始终满足 <code>slow &lt; 2</code>，全部保留）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：同一值超过 2 次</div>
    <code>nums = [1,1,1,1,1] → 2, nums = [1,1,...]</code>（第三个及以后的 1 被跳过）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：混合重复</div>
    <code>nums = [0,0,1,1,1,1,2,3,3] → 7</code>（四个 1 只保留两个，与示例 2 一致）
</div>""",
    },
    "remove-duplicates-from-sorted-list": {
        "type": "链表指针",
        "difficulty": "简单",
        "frontend_id": "83",
        "title": "删除排序链表中的重复元素",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>给定一个<strong>已排序</strong>的链表的头节点 <code>head</code>。</p>
<p><strong>删除所有重复的元素</strong>，使每个元素<strong>只出现一次</strong>。返回<strong>已排序</strong>的链表。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：head = [1,1,2]</div>
    <div class="example-output">输出：[1,2]</div>
    <div class="example-explain">两个 1 只保留第一个，接着接到 2。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：head = [1,1,2,3,3]</div>
    <div class="example-output">输出：[1,2,3]</div>
    <div class="example-explain">1、3 各删去多余副本，每个值在结果中恰好出现一次。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>curr</code></td><td>ListNode*</td><td><b>定义</b>：结果链表中「已确认保留」的最后一个节点，初始为 <code>head</code>（空链表则直接返回）<br><b>维护</b>：<code>head..curr</code> 上每个值至多出现一次，且与 <code>curr.next</code> 之后的未处理段相连<br><b>更新</b>：若后继与 <code>curr.val</code> 相同则只改 <code>curr.next</code> 跳过重复节点；否则 <code>curr = curr.next</code> 前进</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：遍历链表把值放进新链表或数组，遇到与上一值相同就跳过——正确，但要额外 O(n) 节点或数组，也没利用「已排序、重复值相邻」。</p>
<p class="thinking-step">2. 有序性：相同值必然连成一段。对当前保留节点 <code>curr</code>，只要 <code>curr.next</code> 与 <code>curr</code> 同值，就说明下一个是多余副本，应摘掉。</p>
<p class="thinking-step">3. 摘掉方式：不移动 <code>curr</code>，令 <code>curr.next = curr.next.next</code>，可能连续多个相同值，用内层 <code>while curr.next and curr.val == curr.next.val</code> 一直跳。</p>
<p class="thinking-step">4. 当 <code>curr.next</code> 为空或值不同，说明 <code>curr</code> 这一段去重完成，<code>curr = curr.next</code> 处理下一段。</p>
<p class="thinking-step">5. 与 #82 对比：本题是「每个值保留一份」；#82 是「凡重复过的值整段删除」。本题通常不需要 <code>dummy</code>，因为从不删掉「当前唯一的一份」。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>head</code> 为空，直接返回</p>
<p class="code-step">2. <code>curr = head</code>，当 <code>curr</code> 非空时循环</p>
<p class="code-step">3. 当 <code>curr.next</code> 存在且 <code>curr.val == curr.next.val</code>：<code>curr.next = curr.next.next</code>（可连续执行，去掉所有同值后继）</p>
<p class="code-step">4. 否则 <code>curr = curr.next</code></p>
<p class="code-step">5. 返回 <code>head</code></p>""",
        "code_python": """# Definition for singly-linked list.
# class ListNode:
#     def __init__(self, val=0, next=None):
#         self.val = val
#         self.next = next

class Solution:
    def deleteDuplicates(self, head: Optional[ListNode]) -> Optional[ListNode]:
        curr = head
        while curr:
            while curr.next and curr.val == curr.next.val:
                curr.next = curr.next.next  # 跳过与 curr 同值的后继
            curr = curr.next
        return head""",
        "code_cpp": """class Solution {
public:
    ListNode* deleteDuplicates(ListNode* head) {
        ListNode* curr = head;
        while (curr) {
            while (curr->next && curr->val == curr->next->val)
                curr->next = curr->next->next;  // 跳过与 curr 同值的后继
            curr = curr->next;
        }
        return head;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 每删一个重复就 <code>curr = curr.next</code>：会漏掉连续三个及以上同值（如 <code>[1,1,1]</code>），应在同值时只改 <code>next</code>、不前进 <code>curr</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 误用 #82 的「整段删除」或 <code>dummy + prev</code>：本题保留每个值的第一个出现，单指针改 <code>next</code> 即可。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 空链表未处理：<code>while curr</code> 自然不执行，直接返回 <code>head == nullptr</code>，勿对空指针访问 <code>curr.next</code>。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空链表</div>
    <code>head = [] → []</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：无重复</div>
    <code>head = [1,2,3] → [1,2,3]</code>（内层 while 不触发，<code>curr</code> 一路前进）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：连续多个相同值</div>
    <code>head = [1,1,1,2] → [1,2]</code>（内层 while 需执行两次摘掉多余 1）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：单节点</div>
    <code>head = [1] → [1]</code>
</div>""",
    },
    "largest-rectangle-in-histogram": {
        "type": "单调栈",
        "difficulty": "困难",
        "frontend_id": "84",
        "title": "柱状图中最大的矩形",
        "time_complexity": "O(n)",
        "space_complexity": "O(n)",
        "description": """<p>给定 <code>n</code> 个非负整数，表示柱状图中各个柱子的高度。每个柱子彼此相邻，且宽度为 <code>1</code>。</p>
<p>求在该柱状图中，能够勾勒出来的矩形的<strong>最大面积</strong>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：heights = [2,1,5,6,2,3]</div>
    <div class="example-output">输出：10</div>
    <div class="example-explain">以高度 5 为短边、宽度 2（下标 2~3）的矩形面积为 10，为最大。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：heights = [2,4]</div>
    <div class="example-output">输出：4</div>
    <div class="example-explain">整段高度 4 的矩形，或单柱高度 4，最大面积为 4。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>st</code></td><td>stack&lt;int&gt;</td><td><b>定义</b>：存下标，栈内对应高度单调<strong>递增</strong>（栈底到栈顶高度非降）<br><b>维护</b>：尚未被「右侧更矮柱子」截断的柱子下标<br><b>更新</b>：当前高度 ≥ 栈顶高度时压入 <code>i</code>；否则弹出栈顶并结算以该柱为<strong>最短边</strong>的矩形</td></tr>
    <tr><td><code>mid</code></td><td>int</td><td><b>定义</b>：被弹出的柱子下标，矩形高度取 <code>heights[mid]</code><br><b>维护</b>：每次 <code>heights[i] &lt; heights[st.top()]</code> 时由 <code>st.pop()</code> 得到<br><b>更新</b>：结算一次最大候选面积后可能继续弹出</td></tr>
    <tr><td><code>left</code></td><td>int</td><td><b>定义</b>：矩形左边界的前一个下标（开区间左端）<br><b>维护</b>：<code>mid</code> 弹出后若栈非空则为 <code>st[-1]</code>，否则为 <code>-1</code><br><b>更新</b>：宽度 <code>w = i - left - 1</code>（左右均为「第一个更矮」的位置）</td></tr>
    <tr><td><code>ans</code></td><td>int</td><td><b>定义</b>：遍历过程中见过的最大矩形面积<br><b>维护</b>：每次弹出 <code>mid</code> 时用 <code>heights[mid] * w</code> 取 max<br><b>更新</b>：<code>ans = max(ans, heights[mid] * (i - left - 1))</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：枚举每一根柱子作为矩形「最短边」，向左右扩展到第一个更矮的柱子——正确，但单柱 O(n)，总体 O(n²)。</p>
<p class="thinking-step">2. 重复劳动：对每根柱子「向左/向右第一个更矮」是同类区间问题；若已知每柱左右边界，面积 = 高 × (右边界 - 左边界 - 1)。</p>
<p class="thinking-step">3. 单调栈：从左到右扫，栈里保持高度递增的下标。遇到 <code>heights[i]</code> 比栈顶矮，说明栈顶柱子的「右边界」就是 <code>i</code>，弹出并结算；左边界是弹出后新栈顶（或 -1）。</p>
<p class="thinking-step">4. 与接雨水对比：接雨水在「变高」时弹出算凹槽；本题在「变矮」时弹出，以被弹出柱为矩形高度向左右撑满。</p>
<p class="thinking-step">5. 收尾：末尾可在 <code>heights</code> 后补一个高度 0 的哨兵，或第二轮把栈里剩余下标全部弹出（右边界视为 <code>n</code>）。</p>""",
        "code_steps": """<p class="code-step">1. 初始化空栈 <code>st</code>，<code>ans = 0</code>；可选 <code>heights.append(0)</code> 作哨兵</p>
<p class="code-step">2. 遍历下标 <code>i</code>，当栈非空且 <code>heights[i] &lt; heights[st[-1]]</code> 时循环</p>
<p class="code-step">3. <code>mid = st.pop()</code>，<code>left = st[-1] if st else -1</code>，<code>w = i - left - 1</code></p>
<p class="code-step">4. <code>ans = max(ans, heights[mid] * w)</code></p>
<p class="code-step">5. 循环结束后 <code>st.append(i)</code>；全部扫完后若未用哨兵，再对栈中剩余下标重复 3~4（右边界为 <code>n</code>）</p>""",
        "code_python": """class Solution:
    def largestRectangleArea(self, heights: list[int]) -> int:
        st = []  # 单调递增栈，存下标
        ans = 0
        heights = heights + [0]  # 哨兵：保证栈内柱子最终被结算

        for i, h in enumerate(heights):
            while st and h < heights[st[-1]]:
                mid = st.pop()
                left = st[-1] if st else -1
                w = i - left - 1
                ans = max(ans, heights[mid] * w)
            st.append(i)

        return ans""",
        "code_cpp": """class Solution {
public:
    int largestRectangleArea(vector<int>& heights) {
        stack<int> st;  // 单调递增栈，存下标
        int ans = 0;
        heights.push_back(0);  // 哨兵

        for (int i = 0; i < heights.size(); i++) {
            while (!st.empty() && heights[i] < heights[st.top()]) {
                int mid = st.top(); st.pop();
                int left = st.empty() ? -1 : st.top();
                int w = i - left - 1;
                ans = max(ans, heights[mid] * w);
            }
            st.push(i);
        }
        return ans;
    }
};
// 时间 O(n)，空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 宽度公式：左边界是「前一个更矮」的下标 <code>left</code>，宽度为 <code>i - left - 1</code>，不是 <code>i - mid</code>（除非左右都扩展到 mid）。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 单调方向与接雨水相反：本题栈内<strong>递增</strong>，在「当前更矮」时弹出；接雨水常是递减栈在「当前更高」时弹出。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记收尾：不用哨兵时，遍历结束后栈内下标仍需以右边界 <code>n</code> 结算，否则会漏掉以末尾柱子为最短边的矩形。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单柱</div>
    <code>heights = [5] → 5</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单调递增</div>
    <code>heights = [1,2,3,4] → 6</code>（取中间 2×3 或 3×2 等，最大为 6）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：全相同高度</div>
    <code>heights = [2,2,2] → 6</code>（整段宽度 3）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：含 0 高度</div>
    <code>heights = [0,2] → 2</code>（0 会把矩形截断）
</div>""",
    },
    "maximal-rectangle": {
        "type": "单调栈",
        "difficulty": "困难",
        "frontend_id": "85",
        "title": "最大矩形",
        "time_complexity": "O(rows × cols)",
        "space_complexity": "O(cols)",
        "description": """<p>给定一个仅包含 <code>0</code> 和 <code>1</code>、大小为 <code>rows × cols</code> 的二维二进制矩阵，找出只包含 <code>1</code> 的最大矩形，并返回其<strong>面积</strong>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：matrix = [["1","0","1","0","0"],["1","0","1","1","1"],["1","1","1","1","1"],["1","0","0","1","0"]]</div>
    <div class="example-output">输出：6</div>
    <div class="example-explain">最大矩形为 2 行 × 3 列（高度 2、宽度 3），面积 6。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：matrix = [["0"]]</div>
    <div class="example-output">输出：0</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：matrix = [["1"]]</div>
    <div class="example-output">输出：1</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>heights[j]</code></td><td>int[]</td><td><b>定义</b>：第 <code>i</code> 行处理完后，第 <code>j</code> 列中「以当前行为底、向上连续为 1」的柱子高度<br><b>维护</b>：扫到 <code>matrix[i][j]=='1'</code> 则 <code>heights[j]+=1</code>，否则置 <code>0</code>（0 截断竖条）<br><b>更新</b>：每处理完一行，<code>heights</code> 就是该行视角下的「柱状图」高度数组</td></tr>
    <tr><td><code>row_ans</code></td><td>int</td><td><b>定义</b>：当前行对应柱状图上的最大矩形面积（即 #84 子问题答案）<br><b>维护</b>：对固定 <code>heights</code> 用单调递增栈求最大矩形<br><b>更新</b>：每行扫完后计算一次，并入全局 <code>ans</code></td></tr>
    <tr><td><code>st</code></td><td>stack&lt;int&gt;</td><td><b>定义</b>：#84 同款，存下标，栈内高度单调递增<br><b>维护</b>：处理当前行 <code>heights</code> 时，在「当前更矮」处弹出并结算<br><b>更新</b>：每行重新清空或复用栈，对该行 <code>heights</code> 从左到右扫描</td></tr>
    <tr><td><code>ans</code></td><td>int</td><td><b>定义</b>：所有行、所有合法矩形中的最大面积<br><b>维护</b>：<code>ans = max(ans, row_ans)</code><br><b>更新</b>：遍历完每一行后取 max</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：枚举矩形的左上、右下角点，检查是否全为 1 再算面积——正确，但 O(rows²×cols²) 或带预处理的 O(rows²×cols²)，数据范围下太慢。</p>
<p class="thinking-step">2. 固定高度：若矩形高度为 <code>h</code>、底边在第 <code>i</code> 行，则它等价于：在由「每列向上连续 1 的长度」形成的柱状图上，找高度至少为 <code>h</code> 的最大宽矩形——仍要枚举 <code>h</code>，不够干脆。</p>
<p class="thinking-step">3. 逐行压缩：按行向下扫，维护 <code>heights[j]</code> = 以当前行为底、第 <code>j</code> 列向上连续 1 的个数。则<strong>任意底边在当前行的最大全 1 矩形</strong>，一定等于「当前 <code>heights</code> 作为柱状图」的最大矩形（LeetCode 84）。</p>
<p class="thinking-step">4. 复用 #84：每行更新 <code>heights</code> 后，用单调栈 O(cols) 求该行柱状图最大面积；共 <code>rows</code> 行，总复杂度 O(rows×cols)。</p>
<p class="thinking-step">5. 关键直觉：矩阵里的矩形底边只能落在某一行上；把问题拆成「底边在第 i 行」的若干子问题，子问题全是柱状图最大矩形。</p>""",
        "code_steps": """<p class="code-step">1. 若矩阵为空返回 0；<code>heights = [0] * cols</code>，<code>ans = 0</code></p>
<p class="code-step">2. 对每一行 <code>i</code>：遍历列 <code>j</code>，<code>matrix[i][j]=='1'</code> 则 <code>heights[j]+=1</code>，否则 <code>heights[j]=0</code></p>
<p class="code-step">3. 调用柱状图最大矩形（单调栈 + 末尾高度 0 哨兵），得到 <code>row_ans</code></p>
<p class="code-step">4. <code>ans = max(ans, row_ans)</code>，处理完所有行后返回 <code>ans</code></p>
<p class="code-step">5. 栈逻辑与 #84 相同：<code>while h &lt; heights[st.top()]</code> 弹出 <code>mid</code>，宽度 <code>i - left - 1</code>，更新答案</p>""",
        "code_python": """class Solution:
    def maximalRectangle(self, matrix: list[list[str]]) -> int:
        if not matrix or not matrix[0]:
            return 0
        rows, cols = len(matrix), len(matrix[0])
        heights = [0] * cols
        ans = 0

        def largest_in_row(h: list[int]) -> int:
            st = []
            row_ans = 0
            for i, hi in enumerate(h + [0]):  # 哨兵结算栈内剩余柱子
                while st and hi < h[st[-1]]:
                    mid = st.pop()
                    left = st[-1] if st else -1
                    w = i - left - 1
                    row_ans = max(row_ans, h[mid] * w)
                st.append(i)
            return row_ans

        for i in range(rows):
            for j in range(cols):
                if matrix[i][j] == "1":
                    heights[j] += 1
                else:
                    heights[j] = 0
            ans = max(ans, largest_in_row(heights))

        return ans""",
        "code_cpp": """class Solution {
public:
    int maximalRectangle(vector<vector<char>>& matrix) {
        if (matrix.empty() || matrix[0].empty()) return 0;
        int rows = matrix.size(), cols = matrix[0].size();
        vector<int> heights(cols, 0);
        int ans = 0;

        auto largestInRow = [&](vector<int>& h) {
            stack<int> st;
            int rowAns = 0;
            h.push_back(0);  // 哨兵
            for (int i = 0; i < (int)h.size(); i++) {
                while (!st.empty() && h[i] < h[st.top()]) {
                    int mid = st.top(); st.pop();
                    int left = st.empty() ? -1 : st.top();
                    int w = i - left - 1;
                    rowAns = max(rowAns, h[mid] * w);
                }
                st.push(i);
            }
            h.pop_back();
            return rowAns;
        };

        for (int i = 0; i < rows; i++) {
            for (int j = 0; j < cols; j++) {
                if (matrix[i][j] == '1') heights[j]++;
                else heights[j] = 0;
            }
            ans = max(ans, largestInRow(heights));
        }
        return ans;
    }
};
// 时间 O(rows×cols)，空间 O(cols)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 字符比较：矩阵元素是 <code>'0'</code>/<code>'1'</code> 字符，不是整数 1，C++/Java 要用引号。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记 <code>heights[j]=0</code>：遇到 0 必须清零该列竖条，否则会把上一段 1 错误延伸到本行。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 每行都要跑完整柱状图算法：不能只对「变化了的列」偷懒，整行 <code>heights</code> 才是当前底边的正确柱状图。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：全 0</div>
    <code>matrix = [["0","0"],["0","0"]] → 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：全 1 小矩阵</div>
    <code>matrix = [["1","1"],["1","1"]] → 4</code>（整表矩形）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：单行多列</div>
    <code>matrix = [["1","1","0","1"]] → 2</code>（底边在该行，柱状图最大宽 2）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：单列</div>
    <code>matrix = [["1"],["1"],["0"],["1"]] → 2</code>（中间 0 截断，最大高度 2 的竖条）
</div>""",
    },
    "partition-list": {
        "type": "链表指针",
        "difficulty": "中等",
        "frontend_id": "86",
        "title": "分隔链表",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>给你一个链表的头节点 <code>head</code> 和一个特定值 <code>x</code> ，请你对链表进行分隔，使得所有 <strong>小于</strong> <code>x</code> 的节点都出现在 <strong>大于或等于</strong> <code>x</code> 的节点之前。</p>
<p>你应当 <strong>保留</strong> 两个分区中每个节点的初始相对位置。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：head = [1,4,3,2,5,2], x = 3</div>
    <div class="example-output">输出：[1,2,2,4,3,5]</div>
    <div class="example-explain">小于 3 的节点按原顺序为 1、2、2；其余为 4、3、5，拼接后满足分区要求。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：head = [2,1], x = 2</div>
    <div class="example-output">输出：[1,2]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>small_dummy</code> / <code>large_dummy</code></td><td>ListNode*</td><td><b>定义</b>：两条结果链表的哨兵头，不存有效值<br><b>维护</b>：分别锚定「&lt;x 段」与「≥x 段」的起始位置<br><b>更新</b>：创建后不再移动，最终用 <code>small_dummy.next</code> 作为答案头</td></tr>
    <tr><td><code>small_tail</code> / <code>large_tail</code></td><td>ListNode*</td><td><b>定义</b>：两条分区链表的尾指针<br><b>维护</b>：始终指向各自已拼接部分的最后一个节点<br><b>更新</b>：每接入一个节点后 <code>tail = tail.next</code></td></tr>
    <tr><td><code>curr</code></td><td>ListNode*</td><td><b>定义</b>：原链表中当前待分类的节点<br><b>维护</b>：从 <code>head</code> 沿 <code>next</code> 扫完整条链<br><b>更新</b>：每轮先按 <code>curr.val</code> 挂到对应尾后，再 <code>curr = curr.next</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先写暴力：把链表所有值拷进数组，按是否 &lt;x 分成两段再重建链表——正确且能保留相对顺序，但多用了 O(n) 额外数组，也没利用「只改指针」这一链表优势。</p>
<p class="thinking-step">2. 重复在哪里？题目不要求排序，只要求「小于 x 的在前、其余在后，且各段内相对顺序不变」——等价于稳定地把节点分成两桶，再头尾相接。</p>
<p class="thinking-step">3. 双桶尾插：维护 <code>small</code> 与 <code>large</code> 两条链，各配哨兵 + 尾指针；扫原链时，节点直接挂到对应桶尾部（尾插保证桶内顺序与原链一致）。</p>
<p class="thinking-step">4. 扫完后把 <code>large</code> 头接到 <code>small</code> 尾后；务必令 <code>large_tail.next = None</code>，否则原链末尾可能仍指向旧后继，形成环。</p>
<p class="thinking-step">5. 每个节点只访问一次，时间 O(n)；仅常数个指针，空间 O(1)（不计返回链表本身）。</p>""",
        "code_steps": """<p class="code-step">1. 创建 <code>small_dummy</code>、<code>large_dummy</code>，尾指针 <code>small_tail</code>、<code>large_tail</code> 初始指向各自哨兵</p>
<p class="code-step">2. <code>curr = head</code>，当 <code>curr</code> 非空：若 <code>curr.val &lt; x</code> 挂到 small 桶尾，否则挂到 large 桶尾；<code>curr = curr.next</code></p>
<p class="code-step">3. <code>large_tail.next = None</code>（截断 large 段，防环）</p>
<p class="code-step">4. <code>small_tail.next = large_dummy.next</code>，返回 <code>small_dummy.next</code></p>""",
        "code_python": """# Definition for singly-linked list.
# class ListNode:
#     def __init__(self, val=0, next=None):
#         self.val = val
#         self.next = next

class Solution:
    def partition(self, head: Optional[ListNode], x: int) -> Optional[ListNode]:
        small_dummy = ListNode(0)
        large_dummy = ListNode(0)
        small_tail = small_dummy
        large_tail = large_dummy
        curr = head

        while curr:
            if curr.val < x:
                small_tail.next = curr
                small_tail = small_tail.next
            else:
                large_tail.next = curr
                large_tail = large_tail.next
            curr = curr.next

        large_tail.next = None          # 截断，避免与原链尾部成环
        small_tail.next = large_dummy.next
        return small_dummy.next""",
        "code_cpp": """class Solution {
public:
    ListNode* partition(ListNode* head, int x) {
        ListNode smallDummy(0), largeDummy(0);
        ListNode* smallTail = &smallDummy;
        ListNode* largeTail = &largeDummy;
        ListNode* curr = head;

        while (curr) {
            if (curr->val < x) {
                smallTail->next = curr;
                smallTail = smallTail->next;
            } else {
                largeTail->next = curr;
                largeTail = largeTail->next;
            }
            curr = curr->next;
        }

        largeTail->next = nullptr;              // 截断，避免成环
        smallTail->next = largeDummy.next;
        return smallDummy.next;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记 <code>large_tail.next = nullptr</code>：原链表最后一个节点的 <code>next</code> 可能仍指向后续节点，拼接后会形成环或多余节点。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 比较条件写错：题目是「严格小于 x」进前段，<code>val == x</code> 应进后段（≥x）。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 用头插法建桶会破坏「相对顺序」——必须用尾插，与遍历顺序一致。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空链表</div>
    <code>head = null, x = 1 → null</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：全部 &lt;x 或全部 ≥x</div>
    <code>head = [1,2], x = 5 → [1,2]；head = [3,4], x = 1 → [3,4]</code>（large 段可能为空，接尾时仍安全）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：x 与节点值相等</div>
    <code>head = [2,1], x = 2 → [1,2]</code>（2 进后段，1 进前段）
</div>""",
    },
    "scramble-string": {
        "type": "二维DP",
        "difficulty": "困难",
        "frontend_id": "87",
        "title": "扰乱字符串",
        "time_complexity": "O(n⁴)",
        "space_complexity": "O(n³)",
        "description": """<p>使用下面描述的算法可以扰乱字符串 <code>s</code> 得到字符串 <code>t</code>：</p>
<ol>
<li>如果字符串的长度为 1，算法停止；</li>
<li>如果长度 &gt; 1：在<strong>某个下标</strong>将 <code>s</code> 分成两个非空子串 <code>x</code> 和 <code>y</code>（<code>s = x + y</code>），再<strong>随机</strong>选择保持 <code>x + y</code> 或交换为 <code>y + x</code>，并对 <code>x</code>、<code>y</code> 递归执行本算法。</li>
</ol>
<p>给你两个<strong>长度相等</strong>的字符串 <code>s1</code> 和 <code>s2</code>，判断 <code>s2</code> 是否是 <code>s1</code> 的扰乱字符串。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：s1 = "great", s2 = "rgeat"</div>
    <div class="example-output">输出：true</div>
    <div class="example-explain">可通过多次分割与（可选）交换子串，把 "great" 扰乱成 "rgeat"。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：s1 = "abcde", s2 = "caebd"</div>
    <div class="example-output">输出：false</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：s1 = "a", s2 = "a"</div>
    <div class="example-output">输出：true</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>dfs(i, j, k)</code> / <code>dp[i][j][k]</code></td><td>bool</td><td><b>定义</b>：<code>s1[i : i+k]</code> 能否经扰乱算法变成 <code>s2[j : j+k]</code><br><b>维护</b>：长度 <code>k=1</code> 时比首字符；<code>k&gt;1</code> 时枚举分割点 <code>p∈[1,k)</code>，尝试「不交换」或「交换」两段子串的两种拼接方式<br><b>更新</b>：任一 <code>p</code> 使左右子问题同时为真则当前为真；否则为假</td></tr>
    <tr><td><code>p</code></td><td>int</td><td><b>定义</b>：当前长度 <code>k</code> 的子串在<strong>第一次分割</strong>时左段长度<br><b>维护</b>：<code>1 ≤ p &lt; k</code>，左段长 <code>p</code>、右段长 <code>k-p</code><br><b>更新</b>：不交换：<code>dfs(i,j,p)∧dfs(i+p,j+p,k-p)</code>；交换：<code>dfs(i,j+k-p,p)∧dfs(i+p,j,k-p)</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：枚举所有分割与是否交换的递归树——状态空间巨大，但子问题重复：同样是「s1 的某连续段能否变成 s2 的某连续段」，只与起点和长度有关。</p>
<p class="thinking-step">2. 重复在哪里？固定起点 <code>(i,j)</code> 与长度 <code>k</code>，无论上层如何分割，答案唯一 → 记忆化 <code>dfs(i,j,k)</code> 或三维 <code>dp[i][j][k]</code>。</p>
<p class="thinking-step">3. 转移直觉：第一次把长度 <code>k</code> 切成左 <code>p</code>、右 <code>k-p</code>。若<strong>不交换</strong>，左对左、右对右；若<strong>交换</strong>，s1 的左段要对上 s2 的右段、s1 的右段对上 s2 的左段（下标用 <code>j+k-p</code> 对齐）。</p>
<p class="thinking-step">4. 剪枝：两段字符 multiset 必须相同（排序后相等或 26 字母计数），否则直接 false，避免无效枚举。</p>
<p class="thinking-step">5. 边界 <code>k=1</code>：单字符能否扰乱 = 是否相等。按长度从小到大填表或自顶向下记忆化，总复杂度约 O(n⁴)（n³ 状态 × 每层 O(n) 分割）。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>len(s1)≠len(s2)</code> 返回 false；令 <code>n=len(s1)</code></p>
<p class="code-step">2. 定义 <code>dfs(i,j,k)</code>：<code>k==1</code> 时返回 <code>s1[i]==s2[j]</code>；若两段排序后不等返回 false</p>
<p class="code-step">3. 枚举 <code>p=1..k-1</code>：若 <code>dfs(i,j,p) and dfs(i+p,j+p,k-p)</code>（不交换）或 <code>dfs(i,j+k-p,p) and dfs(i+p,j,k-p)</code>（交换）成立，返回 true</p>
<p class="code-step">4. 全部 <code>p</code> 失败则 false；入口 <code>dfs(0,0,n)</code>（配合 <code>@cache</code> 或三维 DP 表）</p>""",
        "code_python": """class Solution:
    def isScramble(self, s1: str, s2: str) -> bool:
        n = len(s1)
        if n != len(s2):
            return False

        from functools import lru_cache

        @lru_cache(maxsize=None)
        def dfs(i: int, j: int, k: int) -> bool:
            if k == 1:
                return s1[i] == s2[j]
            if sorted(s1[i : i + k]) != sorted(s2[j : j + k]):
                return False
            for p in range(1, k):
                # 不交换：左对左、右对右
                if dfs(i, j, p) and dfs(i + p, j + p, k - p):
                    return True
                # 交换：s1 左段 ↔ s2 右段
                if dfs(i, j + k - p, p) and dfs(i + p, j, k - p):
                    return True
            return False

        return dfs(0, 0, n)""",
        "code_cpp": """class Solution {
public:
    bool isScramble(string s1, string s2) {
        int n = s1.size();
        if (n != (int)s2.size()) return false;

        vector<vector<vector<char>>> dp(
            n, vector<vector<char>>(n, vector<char>(n + 1, 0)));

        for (int i = 0; i < n; i++)
            for (int j = 0; j < n; j++)
                dp[i][j][1] = (s1[i] == s2[j]);

        for (int k = 2; k <= n; k++) {
            for (int i = 0; i + k <= n; i++) {
                for (int j = 0; j + k <= n; j++) {
                    bool ok = false;
                    for (int p = 1; p < k && !ok; p++) {
                        if ((dp[i][j][p] && dp[i + p][j + p][k - p]) ||
                            (dp[i][j + k - p][p] && dp[i + p][j][k - p]))
                            ok = true;
                    }
                    dp[i][j][k] = ok;
                }
            }
        }
        return dp[0][0][n];
    }
};
// 时间 O(n⁴)，空间 O(n³)；可在转移前加字符计数剪枝""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 「交换」时 s2 左段起点是 <code>j + k - p</code>，不是 <code>j + p</code>——右段长度仍是 <code>p</code>，与 s1 左段对齐。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记字符 multiset 剪枝：字母组成不同必为 false，否则会多算大量无效 <code>p</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 分割点 <code>p</code> 必须满足 <code>1 ≤ p &lt; k</code>，两段都非空；<code>k=1</code> 不能进分割循环。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单字符相同/不同</div>
    <code>s1="a", s2="a" → true；s1="a", s2="b" → false</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：字母相同但无法扰乱</div>
    <code>s1="abc", s2="bca" → false</code>（计数相同仍可能无解）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：完全相同</div>
    <code>s1="abcd", s2="abcd" → true</code>（始终可选「不交换」一路到底）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：经典 true</div>
    <code>s1="great", s2="rgeat" → true</code>
</div>""",
    },
    "remove-duplicates-from-sorted-list-ii": {
        "type": "链表指针",
        "difficulty": "中等",
        "frontend_id": "82",
        "title": "删除排序链表中的重复元素 II",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>给定一个<strong>已排序</strong>的链表的头节点 <code>head</code>。</p>
<p>删除原始链表中所有<strong>重复</strong>数字的节点，只留下<strong>不同</strong>的数字。</p>
<p>返回<strong>已排序</strong>的链表。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：head = [1,2,3,3,4,4,5]</div>
    <div class="example-output">输出：[1,2,5]</div>
    <div class="example-explain">值为 3、4 的节点各出现两次，整段重复块都要删掉，只保留各出现一次的 1、2、5。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：head = [1,1,1,2,3]</div>
    <div class="example-output">输出：[2,3]</div>
    <div class="example-explain">开头连续三个 1 全部删除，链表从 2 开始。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>dummy</code></td><td>ListNode*</td><td><b>定义</b>：哨兵头节点，<code>dummy.next = head</code><br><b>维护</b>：始终位于真实头节点之前，便于在「整段重复块含头节点」时改链<br><b>更新</b>：创建后不再移动，最终返回 <code>dummy.next</code></td></tr>
    <tr><td><code>prev</code></td><td>ListNode*</td><td><b>定义</b>：结果链表中「已确定保留」的最后一个节点，初始为 <code>dummy</code><br><b>维护</b>：<code>dummy.next..prev</code> 均为只出现一次的节点；遇到重复块时 <code>prev</code> 不动，只改 <code>prev.next</code> 跳过整段<br><b>更新</b>：当前节点 <code>curr</code> 无重复后继时 <code>prev = curr</code>；跳过重复块后执行 <code>prev.next = curr</code>（<code>curr</code> 已是下一段首节点）</td></tr>
    <tr><td><code>curr</code></td><td>ListNode*</td><td><b>定义</b>：扫描指针，从 <code>head</code> 向右检查是否进入重复块<br><b>维护</b>：若 <code>curr.val == curr.next.val</code>，则从 <code>curr</code> 起整段同值节点都要删除<br><b>更新</b>：无重复时 <code>curr = curr.next</code>；有重复时 <code>while curr and curr.val == dup_val: curr = curr.next</code>，再令 <code>prev.next = curr</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：用哈希表统计每个值出现次数，再开新链表只接出现一次的节点——正确但 O(n) 额外空间，且没利用「已排序、相同值相邻」。</p>
<p class="thinking-step">2. 和 #83（每个值只删多余份、保留一份）对比：本题是「只要出现过重复，该值的所有节点都删」。因此不能边扫边保留，而要识别「连续相同值的一段」并整段跳过。</p>
<p class="thinking-step">3. 有序性：重复值必然形成连续块。若 <code>curr.next</code> 与 <code>curr</code> 同值，则 <code>curr</code> 所在块至少两个节点，整块作废；用 <code>while</code> 把 <code>curr</code> 推到块后第一个不同值（或 <code>null</code>）。</p>
<p class="thinking-step">4. 谁改 <code>next</code>？删除的是「下一段要接上的位置」的前驱。用 <code>prev</code> 表示结果链尾；跳过重复块后 <code>prev.next = curr</code>，且 <code>prev</code> 不前进（因为刚删掉的块可能包含原 <code>prev</code> 的下一个节点）。仅当 <code>curr</code> 无重复后继时才 <code>prev = curr</code>。</p>
<p class="thinking-step">5. 头节点可能是重复块（如 <code>[1,1,1,2,3]</code>）——加 <code>dummy</code>，令 <code>prev = dummy</code>，与删中间块同一套逻辑；一遍扫描 O(n)，O(1) 额外指针。</p>""",
        "code_steps": """<p class="code-step">1. <code>dummy = ListNode(0, head)</code>，<code>prev = dummy</code>，<code>curr = head</code></p>
<p class="code-step">2. 当 <code>curr</code> 非空：若 <code>curr.next</code> 存在且 <code>curr.val == curr.next.val</code>，记下 <code>dup_val</code>，<code>while curr and curr.val == dup_val: curr = curr.next</code>，再 <code>prev.next = curr</code></p>
<p class="code-step">3. 否则（<code>curr</code> 在结果中保留）：<code>prev = curr</code>，<code>curr = curr.next</code></p>
<p class="code-step">4. 返回 <code>dummy.next</code></p>""",
        "code_python": """# Definition for singly-linked list.
# class ListNode:
#     def __init__(self, val=0, next=None):
#         self.val = val
#         self.next = next

class Solution:
    def deleteDuplicates(self, head: Optional[ListNode]) -> Optional[ListNode]:
        dummy = ListNode(0, head)  # 哨兵，处理头节点即重复块
        prev, curr = dummy, head

        while curr:
            if curr.next and curr.val == curr.next.val:
                dup_val = curr.val
                while curr and curr.val == dup_val:  # 跳过整段重复块
                    curr = curr.next
                prev.next = curr
            else:
                prev = curr
                curr = curr.next

        return dummy.next""",
        "code_cpp": """class Solution {
public:
    ListNode* deleteDuplicates(ListNode* head) {
        ListNode dummy(0, head);  // 哨兵，处理头节点即重复块
        ListNode* prev = &dummy;
        ListNode* curr = head;

        while (curr) {
            if (curr->next && curr->val == curr->next->val) {
                int dupVal = curr->val;
                while (curr && curr->val == dupVal)  // 跳过整段重复块
                    curr = curr->next;
                prev->next = curr;
            } else {
                prev = curr;
                curr = curr->next;
            }
        }
        return dummy.next;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 套用 #83 的「保留一份」逻辑：本题重复值要<strong>全部</strong>删除，不能把 <code>curr</code> 当作保留节点直接 <code>prev = curr</code> 再只删后继。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 跳过重复块后误执行 <code>prev = curr</code>：此时 <code>curr</code> 尚未验证是否无重复，应等下一轮循环；只有走 <code>else</code> 分支才移动 <code>prev</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记 <code>dummy</code>：头节点属于重复块时（如全 1），没有前驱可改 <code>next</code>，必须用哨兵统一接链。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空链表</div>
    <code>head = [] → []</code>（循环不执行，返回 <code>dummy.next == null</code>）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：无重复</div>
    <code>head = [1,2,3] → [1,2,3]</code>（始终走 else，<code>prev</code> 逐节点前进）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：全部为同一重复值</div>
    <code>head = [1,1,1] → []</code>（<code>prev</code> 停在 dummy，<code>prev.next = null</code>）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：单节点</div>
    <code>head = [1] → [1]</code>（无 <code>curr.next</code>，直接保留）
</div>""",
    },
    "remove-element": {
        "type": "双指针",
        "difficulty": "简单",
        "frontend_id": "27",
        "title": "移除元素",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>给你一个数组 <code>nums</code> 和一个值 <code>val</code>，你需要 <strong>原地</strong> 移除所有数值等于 <code>val</code> 的元素。元素的顺序可能发生改变。然后返回 <code>nums</code> 中与 <code>val</code> 不同的元素的数量。</p>
<p>假设 <code>nums</code> 中不等于 <code>val</code> 的元素数量为 <code>k</code>，要通过此题，您需要执行以下操作：</p>
<ul>
<li>更改 <code>nums</code> 数组，使 <code>nums</code> 的前 <code>k</code> 个元素包含不等于 <code>val</code> 的元素。<code>nums</code> 的其余元素和 <code>nums</code> 的大小并不重要。</li>
<li>返回 <code>k</code>。</li>
</ul>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [3,2,2,3], val = 3</div>
    <div class="example-output">输出：2, nums = [2,2,_,_]</div>
    <div class="example-explain">函数应返回 k = 2，并且 nums 中的前两个元素均为 2。返回的 k 个元素之外留下什么并不重要。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [0,1,2,2,3,0,4,2], val = 2</div>
    <div class="example-output">输出：5, nums = [0,1,4,0,3,_,_,_]</div>
    <div class="example-explain">函数应返回 k = 5，并且 nums 中的前五个元素为 0,0,1,3,4（顺序可任意）。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>slow</code></td><td>int</td><td><b>定义</b>：下一个「保留元素」应写入的下标，也是当前已保留元素个数<br><b>维护</b>：初始 <code>slow = 0</code>；<code>nums[0..slow-1]</code> 均为不等于 <code>val</code> 的元素<br><b>更新</b>：当 <code>nums[fast] != val</code> 时，执行 <code>nums[slow] = nums[fast]; slow++</code></td></tr>
    <tr><td><code>fast</code></td><td>int</td><td><b>定义</b>：扫描指针，从 <code>0</code> 到 <code>n-1</code> 遍历整个数组<br><b>维护</b>：每轮检查 <code>nums[fast]</code> 是否等于 <code>val</code>，等于则跳过（不写），不等于则复制到保留区<br><b>更新</b>：每轮循环末尾 <code>fast++</code>，直到遍历完所有元素</td></tr>
    <tr><td><code>k</code>（返回值）</td><td>int</td><td><b>定义</b>：数组中不等于 <code>val</code> 的元素个数<br><b>维护</b>：等于循环结束后的 <code>slow</code>（每保留一个元素 <code>slow</code> 就 +1）<br><b>更新</b>：循环结束后直接返回 <code>slow</code>，无需额外计数器</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：开一个新数组 <code>res</code>，从左到右扫 <code>nums</code>，遇到不等于 <code>val</code> 的就 <code>append</code>——逻辑对，但用了 O(n) 额外空间，题目要求原地修改。</p>
<p class="thinking-step">2. 重复在哪里？每个元素只需判断一次「要不要保留」，保留的元素要紧凑写到数组前部。我不需要真正「删除」，只需把要保留的值覆盖到前面即可。</p>
<p class="thinking-step">3. 双指针：用 <code>slow</code> 标记下一个写入位置（也是已保留个数），用 <code>fast</code> 从 <code>0</code> 开始扫描。若 <code>nums[fast] != val</code>，就把它写到 <code>nums[slow]</code> 并 <code>slow++</code>。</p>
<p class="thinking-step">4. 为什么可以覆盖？<code>slow</code> 永远 ≤ <code>fast</code>：每遇到一个要移除的元素，<code>slow</code> 不动而 <code>fast</code> 前进，所以写入位置不会越过当前扫描位置，不会覆盖尚未处理的元素。</p>
<p class="thinking-step">5. 最终 <code>nums[0..slow-1]</code> 即为保留结果，返回 <code>slow</code>。每个元素访问一次，时间 O(n)，仅用两个下标，空间 O(1)。本题不要求保持原顺序，此写法最直观。</p>""",
        "code_steps": """<p class="code-step">1. 令 <code>slow = 0</code>，表示保留区下一个写入位置</p>
<p class="code-step">2. <code>for fast in range(len(nums))</code>：若 <code>nums[fast] != val</code>，则 <code>nums[slow] = nums[fast]</code>，<code>slow += 1</code></p>
<p class="code-step">3. 循环结束，<code>nums[0..slow-1]</code> 为所有不等于 <code>val</code> 的元素</p>
<p class="code-step">4. 返回 <code>slow</code> 作为保留元素个数 <code>k</code></p>""",
        "code_python": """class Solution:
    def removeElement(self, nums: List[int], val: int) -> int:
        slow = 0  # nums[0..slow-1] 为已保留的元素
        for fast in range(len(nums)):
            if nums[fast] != val:
                nums[slow] = nums[fast]
                slow += 1
        return slow""",
        "code_cpp": """class Solution {
public:
    int removeElement(vector<int>& nums, int val) {
        int slow = 0;  // nums[0..slow-1] 为已保留的元素
        for (int fast = 0; fast < nums.size(); fast++) {
            if (nums[fast] != val) {
                nums[slow] = nums[fast];
                slow++;
            }
        }
        return slow;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 返回值是 <code>slow</code> 而不是 <code>slow - 1</code>：本题 <code>slow</code> 表示「已保留个数」，与 #26 去重题（<code>slow</code> 是最后下标）语义不同。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 写入顺序错误：应先判断 <code>nums[fast] != val</code> 再写入并 <code>slow++</code>，遇到 <code>val</code> 时 <code>slow</code> 不能动。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 误以为必须保持原顺序：本题允许打乱顺序，从左到右覆盖即可；若强行保持顺序需更复杂的双指针写法，此处不必。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空数组</div>
    <code>nums = [], val = 1 → 0</code>（循环不执行，直接返回 0）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：全部为 val</div>
    <code>nums = [3,3,3], val = 3 → 0</code>（无元素被保留，<code>slow</code> 始终为 0）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：无 val</div>
    <code>nums = [1,2,3], val = 4 → 3, nums = [1,2,3]</code>（每个元素都被保留，<code>slow</code> 最终为 3）
</div>""",
    },

    "find-the-index-of-the-first-occurrence-in-a-string": {
        "type": "字符串模拟",
        "difficulty": "简单",
        "frontend_id": "28",
        "title": "找出字符串中第一个匹配项的下标",
        "time_complexity": "O(n·m)",
        "space_complexity": "O(1)",
        "description": """<p>给你两个字符串 <code>haystack</code> 和 <code>needle</code>，请你在 <code>haystack</code> 字符串中找出 <code>needle</code> 字符串的第一个匹配项的下标（下标从 0 开始）。如果 <code>needle</code> 不是 <code>haystack</code> 的一部分，则返回 <code>-1</code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：haystack = "sadbutsad", needle = "sad"</div>
    <div class="example-output">输出：0</div>
    <div class="example-explain">"sad" 在下标 0 和 6 处匹配，第一个匹配项的下标是 0。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：haystack = "leetcode", needle = "leeto"</div>
    <div class="example-output">输出：-1</div>
    <div class="example-explain">"leeto" 没有在 "leetcode" 中出现。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：<code>haystack</code> 中尝试作为匹配起点的下标<br><b>维护</b>：从 <code>0</code> 到 <code>n - m</code> 枚举每个可能起点<br><b>更新</b>：每轮外层循环 <code>i++</code>，直到找到匹配或枚举完毕</td></tr>
    <tr><td><code>j</code></td><td>int</td><td><b>定义</b>：当前正在比对的 <code>needle</code> 内偏移量<br><b>维护</b>：当 <code>haystack[i+j] == needle[j]</code> 时同步前进，否则本轮起点 <code>i</code> 失败<br><b>更新</b>：匹配成功则 <code>j++</code>；若 <code>j == m</code> 说明整段 <code>needle</code> 匹配完成</td></tr>
    <tr><td><code>m</code></td><td>int</td><td><b>定义</b>：<code>needle</code> 的长度<br><b>维护</b>：循环中用于判断「从 <code>i</code> 起是否还能放下整段 <code>needle</code>」以及「<code>j</code> 是否已扫完 <code>needle</code>」<br><b>更新</b>：初始化时 <code>m = len(needle)</code>，循环中不变</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：在 <code>haystack</code> 的每个下标 <code>i</code> 尝试把 <code>needle</code> 对齐上去，逐字符比较——逻辑直接，但最坏要试 O(n) 个起点、每次比 O(m) 个字符。</p>
<p class="thinking-step">2. 重复在哪里？每个起点 <code>i</code> 都在做同一件事：检查 <code>haystack[i..i+m-1]</code> 是否等于 <code>needle</code>。一旦某字符不等就可以立刻放弃当前 <code>i</code>。</p>
<p class="thinking-step">3. 优化起点范围：若 <code>i + m &gt; n</code>，后面再也放不下整段 <code>needle</code>，所以 <code>i</code> 只需从 <code>0</code> 到 <code>n - m</code>（<code>n</code> 为 <code>haystack</code> 长度）。</p>
<p class="thinking-step">4. 内层用 <code>j</code> 从 <code>0</code> 到 <code>m-1</code> 比较 <code>haystack[i+j]</code> 与 <code>needle[j]</code>；若全程相等则返回 <code>i</code>，否则继续下一个起点。</p>
<p class="thinking-step">5. 全部起点都失败则返回 <code>-1</code>。本题数据规模下暴力足够；KMP 等算法可把均摊复杂度降到 O(n+m)，但实现更重，简单题先掌握双下标模拟即可。</p>""",
        "code_steps": """<p class="code-step">1. 令 <code>n = len(haystack)</code>，<code>m = len(needle)</code></p>
<p class="code-step">2. 外层 <code>for i in range(n - m + 1)</code>：以 <code>i</code> 为起点尝试匹配</p>
<p class="code-step">3. 内层 <code>j</code> 从 <code>0</code> 到 <code>m-1</code>：若 <code>haystack[i+j] != needle[j]</code> 则跳出内层，换下一个 <code>i</code></p>
<p class="code-step">4. 若内层未提前跳出（<code>j == m</code>），说明匹配成功，返回 <code>i</code></p>
<p class="code-step">5. 所有起点均失败，返回 <code>-1</code></p>""",
        "code_python": """class Solution:
    def strStr(self, haystack: str, needle: str) -> int:
        n, m = len(haystack), len(needle)
        for i in range(n - m + 1):          # 枚举每个可能的起点
            j = 0
            while j < m and haystack[i + j] == needle[j]:
                j += 1                      # 逐字符对齐 needle
            if j == m:                      # 整段 needle 匹配完成
                return i
        return -1""",
        "code_cpp": """class Solution {
public:
    int strStr(string haystack, string needle) {
        int n = haystack.size(), m = needle.size();
        for (int i = 0; i <= n - m; i++) {  // 枚举每个可能的起点
            int j = 0;
            while (j < m && haystack[i + j] == needle[j]) {
                j++;                         // 逐字符对齐 needle
            }
            if (j == m) return i;            // 整段匹配完成
        }
        return -1;
    }
};
// 时间 O(n·m)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 外层循环边界是 <code>i &lt;= n - m</code>（即 <code>range(n - m + 1)</code>），漏掉最后一个合法起点会错。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 内层比较要用 <code>haystack[i + j]</code> 而不是 <code>haystack[j]</code>，起点偏移 <code>i</code> 不能丢。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 匹配成功条件是 <code>j == m</code>（扫完整个 needle），不是 <code>j == m - 1</code>；提前 <code>return i</code> 前务必确认内层完整通过。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：needle 比 haystack 长</div>
    <code>haystack = "a", needle = "aa" → -1</code>（<code>n - m + 1 &lt;= 0</code>，外层不执行）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：完全相等</div>
    <code>haystack = "abc", needle = "abc" → 0</code>（第一个起点即匹配）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：首字符相同但后续失败</div>
    <code>haystack = "aaaaa", needle = "aab" → -1</code>（多个起点共享前缀，需在第三位发现不等）
</div>""",
    },

    "decode-ways": {
        "type": "一维DP",
        "difficulty": "中等",
        "frontend_id": "91",
        "title": "解码方法",
        "time_complexity": "O(n)（n 为字符串长度，每位至多看一位与两位切分）",
        "space_complexity": "O(1)（滚动两个状态；数组版 dp 为 O(n)）",
        "description": """<p>一条包含字母 <code>A-Z</code> 的消息通过以下映射进行了 <strong>编码</strong>：</p>
<p><code>"1" → 'A'</code>，<code>"2" → 'B'</code>，…，<code>"25" → 'Y'</code>，<code>"26" → 'Z'</code>。</p>
<p>然而，在 <strong>解码</strong> 已编码的消息时，有些编码被包含在其它编码当中（如 <code>"2"</code> 与 <code>"5"</code> 也可组成 <code>"25"</code>）。</p>
<p>给你一个只含数字的 <strong>非空</strong> 字符串 <code>s</code>，请计算并返回 <strong>解码</strong> 方法的 <strong>总数</strong>。若无法合法解码整个字符串，返回 <code>0</code>。</p>
<p>题目数据保证答案为 32 位整数。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：s = "12"</div>
    <div class="example-output">输出：2</div>
    <div class="example-explain">可解码为 <code>"AB"</code>（1, 2）或 <code>"L"</code>（12）。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：s = "226"</div>
    <div class="example-output">输出：3</div>
    <div class="example-explain"><code>"BZ"</code>（2, 26）、<code>"VF"</code>（22, 6）、<code>"BBF"</code>（2, 2, 6）。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：s = "06"</div>
    <div class="example-output">输出：0</div>
    <div class="example-explain"><code>"06"</code> 不能作为合法两位编码（前导零），整串无法解码。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>dp[i]</code>（或 <code>prev2, prev1</code>）</td><td>int</td><td><b>定义</b>：前缀 <code>s[0..i)</code>（长度为 <code>i</code>）的合法解码方案总数<br><b>维护</b>：<code>dp[0]=1</code> 表示空前缀一种方式；推到 <code>i</code> 时只看<strong>最后一格</strong>单独解码或<strong>最后两格</strong>一起解码<br><b>更新</b>：若末位单字符合法则 <code>+= dp[i-1]</code>；若末两位在 10–26 则 <code>+= dp[i-2]</code></td></tr>
    <tr><td><code>prev1</code></td><td>int</td><td><b>定义</b>：滚动数组中当前的 <code>dp[i-1]</code>（上一前缀的方案数）<br><b>维护</b>：每处理完位置 <code>i</code>，该值将成为下一轮的「前一项」<br><b>更新</b>：每轮先保存旧 <code>prev1</code> 到 <code>prev2</code>，再把新算出的 <code>cur</code> 赋给 <code>prev1</code></td></tr>
    <tr><td><code>prev2</code></td><td>int</td><td><b>定义</b>：滚动数组中的 <code>dp[i-2]</code><br><b>维护</b>：与 <code>prev1</code> 同步前移，供「两位一组」转移使用<br><b>更新</b>：<code>prev2, prev1 = prev1, cur</code> 式滚动</td></tr>
    <tr><td><code>cur</code></td><td>int</td><td><b>定义</b>：正在计算的 <code>dp[i]</code><br><b>维护</b>：每轮从 0 累加：单字符分支 + 双字符分支（各自判合法）<br><b>更新</b>：若 <code>cur==0</code> 且已无法延续，可提前结束；最终 <code>prev1</code> 即为 <code>dp[n]</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：从左到右 DFS，每位尝试切 1 个或 2 个数字，遇到非法（如前导零、&gt;26）回溯。分支在重叠子问题上爆炸，<code>n=100</code> 会超时。</p>
<p class="thinking-step">2. 重复在哪里？「前 <code>i</code> 个字符有多少种解码」只依赖更短前缀的方案数，与具体字母路径无关——同一前缀被不同 DFS 路径反复访问。</p>
<p class="thinking-step">3. 关键转化：设 <code>f(i)</code> = <code>s[0..i)</code> 的方案数。最后一刀要么只取 <code>s[i-1]</code>（不能是单独的 <code>'0'</code>），要么取 <code>s[i-2..i)</code> 且数值在 [10,26]（单 digit 的 1–9 走一位分支）。则 <code>f(i) = f(i-1)的合法贡献 + f(i-2)的合法贡献</code>，与 #70 爬楼梯「最后一步 1 或 2」同形，但每步要先判字符是否允许切分。</p>
<p class="thinking-step">4. 手推 <code>"226"</code>：<code>f(0)=1</code>；<code>"2"</code>→1；<code>"22"</code> 可 2+2 或 22→2；<code>"226"</code> 末位 6 单独、或 26 一起→3，与样例一致。</p>
<p class="thinking-step">5. <code>"06"</code>：首位单独 0 非法，两位 06 也非法，<code>f(1)=0</code> 传导使答案为 0——前导零必须在转移里挡掉，不能当普通一位数字。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>s[0]=='0'</code> 或空串，直接返回 0</p>
<p class="code-step">2. 初始化 <code>prev2=1</code>（<code>dp[0]</code>）、<code>prev1=1</code>（<code>dp[1]</code> 在首字符非 0 时）</p>
<p class="code-step">3. 对 <code>i</code> 从 2 到 <code>n</code>，令 <code>cur=0</code></p>
<p class="code-step">4. 单字符：若 <code>s[i-1]!='0'</code>，则 <code>cur += prev1</code></p>
<p class="code-step">5. 双字符：取 <code>two = int(s[i-2:i])</code>，若 <code>10 &lt;= two &lt;= 26</code>，则 <code>cur += prev2</code></p>
<p class="code-step">6. 滚动 <code>prev2, prev1 = prev1, cur</code>；若中途 <code>cur==0</code> 可继续（后面仍可能为 0）</p>
<p class="code-step">7. 返回 <code>prev1</code>（即 <code>dp[n]</code>）</p>""",
        "code_python": """class Solution:
    def numDecodings(self, s: str) -> int:
        if not s or s[0] == "0":
            return 0
        n = len(s)
        prev2, prev1 = 1, 1
        for i in range(2, n + 1):
            cur = 0
            if s[i - 1] != "0":
                cur += prev1
            two = int(s[i - 2 : i])
            if 10 <= two <= 26:
                cur += prev2
            prev2, prev1 = prev1, cur
        return prev1""",
        "code_cpp": """class Solution {
public:
    int numDecodings(string s) {
        if (s.empty() || s[0] == '0') return 0;
        int n = s.size();
        long prev2 = 1, prev1 = 1;
        for (int i = 2; i <= n; ++i) {
            long cur = 0;
            if (s[i - 1] != '0') cur += prev1;
            int two = (s[i - 2] - '0') * 10 + (s[i - 1] - '0');
            if (two >= 10 && two <= 26) cur += prev2;
            prev2 = prev1;
            prev1 = cur;
        }
        return (int)prev1;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忽略前导零：两位编码必须是 10–26；<code>"06"</code>、<code>"01"</code> 不能走双字符分支，且单独的 <code>'0'</code> 不能走单字符分支，否则会把非法串算成有解。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 与爬楼梯混淆：不是无脑 <code>dp[i]=dp[i-1]+dp[i-2]</code>，每一位转移前都要判当前切分是否对应 1–26 的合法映射。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 初始化 <code>dp[1]</code>：仅当 <code>s[0]!='0'</code> 时为 1；若首字符为 0，整个答案为 0，不要默认 <code>dp[1]=1</code>。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：示例 1</div>
    <code>s = "12" → 2</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：前导零</div>
    <code>s = "06" → 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：含 10/20 边界</div>
    <code>s = "10" → 1</code>（只能 10，不能 1+0）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：单字符</div>
    <code>s = "8" → 1</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：全串 0</div>
    <code>s = "0" → 0</code>
</div>""",
    },

    "divide-two-integers": {
        "type": "数学模拟",
        "difficulty": "中等",
        "frontend_id": "29",
        "title": "两数相除",
        "time_complexity": "O(log²n)",
        "space_complexity": "O(1)",
        "description": """<p>给你两个整数，被除数 <code>dividend</code> 和除数 <code>divisor</code>。将两数相除，要求 <strong>不使用</strong> 乘法、除法和取余运算。</p>
<p>整数除法应该向零截断，也就是截去（<code>truncate</code>）其小数部分。例如，<code>8.345</code> 将被截断为 <code>8</code>，<code>-2.7335</code> 将被截断至 <code>-2</code>。</p>
<p>返回被除数 <code>dividend</code> 除以除数 <code>divisor</code> 得到的 <strong>商</strong>。</p>
<p><strong>注意：</strong>假设我们的环境只能存储 <strong>32 位</strong> 有符号整数，其数值范围是 <code>[−2<sup>31</sup>, 2<sup>31</sup> − 1]</code>。本题中，如果商 <strong>严格大于</strong> <code>2<sup>31</sup> − 1</code>，则返回 <code>2<sup>31</sup> − 1</code>；如果商 <strong>严格小于</strong> <code>-2<sup>31</sup></code>，则返回 <code>-2<sup>31</sup></code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：dividend = 10, divisor = 3</div>
    <div class="example-output">输出：3</div>
    <div class="example-explain">10/3 = 3.33333..，向零截断后得到 3。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：dividend = 7, divisor = -3</div>
    <div class="example-output">输出：-2</div>
    <div class="example-explain">7/-3 = -2.33333..，向零截断后得到 -2。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>sign</code></td><td>int</td><td><b>定义</b>：最终商的符号，<code>+1</code> 或 <code>-1</code><br><b>维护</b>：由 <code>dividend</code> 与 <code>divisor</code> 异号则为 <code>-1</code>，同号为 <code>+1</code><br><b>更新</b>：在转绝对值之前一次性确定，循环中不变</td></tr>
    <tr><td><code>a</code></td><td>long</td><td><b>定义</b>：被除数的绝对值，表示「还剩多少没减完」<br><b>维护</b>：每轮外层循环从 <code>a</code> 中减去一块 <code>temp</code>，直到 <code>a &lt; b</code><br><b>更新</b>：初始化 <code>a = abs(dividend)</code>；每轮 <code>a -= temp</code></td></tr>
    <tr><td><code>b</code></td><td>long</td><td><b>定义</b>：除数的绝对值，作为每次「加倍试探」的基准<br><b>维护</b>：全程不变，用于判断 <code>a</code> 是否还能再减以及内层左移的上界<br><b>更新</b>：初始化 <code>b = abs(divisor)</code>，循环中不变</td></tr>
    <tr><td><code>temp</code></td><td>long</td><td><b>定义</b>：当前这一轮准备一次性减去的「块」，等于 <code>b × 2<sup>k</sup></code><br><b>维护</b>：内层循环通过左移不断加倍，直到再加倍会超过 <code>a</code><br><b>更新</b>：每轮外层开始时重置为 <code>b</code>，内层满足条件时 <code>temp &lt;&lt;= 1</code></td></tr>
    <tr><td><code>multiple</code></td><td>long</td><td><b>定义</b>：与 <code>temp</code> 同步的权重，表示本轮减去的块相当于多少个 <code>b</code><br><b>维护</b>：<code>temp</code> 每左移一位，<code>multiple</code> 也左移一位（即 ×2）<br><b>更新</b>：每轮外层重置为 <code>1</code>；减完后 <code>quotient += multiple</code></td></tr>
    <tr><td><code>quotient</code></td><td>long</td><td><b>定义</b>：累加得到的商（绝对值部分）<br><b>维护</b>：每从 <code>a</code> 减去一块 <code>temp</code>，就把对应权重 <code>multiple</code> 加入商<br><b>更新</b>：初始化 <code>0</code>；每轮 <code>quotient += multiple</code>，最后乘 <code>sign</code> 并裁剪到 32 位范围</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：用 <code>while a &gt;= b</code> 每次 <code>a -= b; quotient++</code>——逻辑对，但 <code>dividend = 2<sup>31</sup>-1, divisor = 1</code> 要循环 20 亿次，必超时。</p>
<p class="thinking-step">2. 重复在哪里？每次只减一个 <code>b</code> 太碎。其实商的本质是「<code>a</code> 里能装下多少个 <code>b</code>」，可以一次减去 <code>2b、4b、8b…</code> 这样的大块，再把对应倍数加进商。</p>
<p class="thinking-step">3. 位运算加倍：内层令 <code>temp = b</code>、<code>multiple = 1</code>，只要 <code>a &gt;= temp &lt;&lt; 1</code> 就同时左移 <code>temp</code> 和 <code>multiple</code>（等价于 ×2，不用乘法）。这样一轮能吃掉尽可能大的一块。</p>
<p class="thinking-step">4. 符号单独处理：先把 <code>dividend、divisor</code> 转绝对值到 <code>a、b</code>，用异或判断 <code>sign</code>；唯一特判 <code>INT_MIN / -1</code> 会溢出，直接返回 <code>INT_MAX</code>。</p>
<p class="thinking-step">5. 累加完乘 <code>sign</code> 后，用 <code>max(INT_MIN, min(INT_MAX, quotient))</code> 裁剪到 32 位。每轮外层减一块、内层加倍，总复杂度 O(log²n)。</p>""",
        "code_steps": """<p class="code-step">1. 特判 <code>dividend == INT_MIN and divisor == -1</code>，直接返回 <code>INT_MAX</code></p>
<p class="code-step">2. 计算 <code>sign</code>，令 <code>a = abs(dividend)</code>、<code>b = abs(divisor)</code>，<code>quotient = 0</code></p>
<p class="code-step">3. 外层 <code>while a &gt;= b</code>：重置 <code>temp = b</code>、<code>multiple = 1</code></p>
<p class="code-step">4. 内层 <code>while a &gt;= temp &lt;&lt; 1</code>：<code>temp &lt;&lt;= 1</code>，<code>multiple &lt;&lt;= 1</code>（找到本轮最大可减块）</p>
<p class="code-step">5. 执行 <code>a -= temp</code>，<code>quotient += multiple</code>，继续外层直到 <code>a &lt; b</code></p>
<p class="code-step">6. 返回 <code>sign * quotient</code> 裁剪到 <code>[INT_MIN, INT_MAX]</code></p>""",
        "code_python": """class Solution:
    def divide(self, dividend: int, divisor: int) -> int:
        INT_MAX = 2**31 - 1
        INT_MIN = -2**31
        if dividend == INT_MIN and divisor == -1:
            return INT_MAX
        sign = -1 if (dividend < 0) ^ (divisor < 0) else 1
        a, b = abs(dividend), abs(divisor)
        quotient = 0
        while a >= b:
            temp, multiple = b, 1
            while a >= temp << 1:       # 加倍试探，找本轮最大块
                temp <<= 1
                multiple <<= 1
            a -= temp
            quotient += multiple
        quotient *= sign
        return max(INT_MIN, min(INT_MAX, quotient))""",
        "code_cpp": """class Solution {
public:
    int divide(int dividend, int divisor) {
        const int INT_MAX = 0x7FFFFFFF;
        const int INT_MIN = 0x80000000;
        if (dividend == INT_MIN && divisor == -1) return INT_MAX;
        int sign = (dividend < 0) ^ (divisor < 0) ? -1 : 1;
        long a = labs((long)dividend), b = labs((long)divisor);
        long quotient = 0;
        while (a >= b) {
            long temp = b, multiple = 1;
            while (a >= (temp << 1)) {   // 加倍试探，找本轮最大块
                temp <<= 1;
                multiple <<= 1;
            }
            a -= temp;
            quotient += multiple;
        }
        quotient *= sign;
        if (quotient > INT_MAX) return INT_MAX;
        if (quotient < INT_MIN) return INT_MIN;
        return (int)quotient;
    }
};
// 时间 O(log²n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 溢出：必须用 <code>long</code> 存 <code>a、b、temp、quotient</code>；<code>INT_MIN / -1</code> 在 32 位下会溢出，需单独返回 <code>INT_MAX</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 内层条件是 <code>a &gt;= temp &lt;&lt; 1</code>（还能再翻倍才移），不是 <code>a &gt;= temp</code>；否则 <code>temp</code> 会多加一位导致减法过量。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 符号用异或 <code>(dividend &lt; 0) ^ (divisor &lt; 0)</code> 判断，转绝对值后再算；最后结果要裁剪到 32 位有符号范围。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：被除数为 0</div>
    <code>dividend = 0, divisor = 5 → 0</code>（<code>a &lt; b</code>，循环不执行）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：溢出边界</div>
    <code>dividend = -2147483648, divisor = -1 → 2147483647</code>（唯一需特判的溢出情形）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：商为 1</div>
    <code>dividend = 3, divisor = 3 → 1</code>（<code>a == b</code>，一轮减完）
</div>""",
    },
    "substring-with-concatenation-of-all-words": {
        "type": "可变滑窗",
        "difficulty": "困难",
        "frontend_id": "30",
        "title": "串联所有单词的子串",
        "time_complexity": "O(n × wordLen)",
        "space_complexity": "O(m)",
        "description": """<p>给定一个字符串 <code>s</code> 和一个字符串数组 <code>words</code>。<code>words</code> 中所有字符串 <strong>长度相同</strong>。</p>
<p><code>s</code> 中的 <strong>串联子串</strong> 是指一个包含 <code>words</code> 中所有字符串以任意顺序排列连接起来的子串。</p>
<p>返回所有串联子串在 <code>s</code> 中的开始索引。你可以以 <strong>任意顺序</strong> 返回答案。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：s = "barfoothefoobarman", words = ["foo","bar"]</div>
    <div class="example-output">输出：[0,9]</div>
    <div class="example-explain">子串 "barfoo"（下标 0）和 "foobar"（下标 9）都是 words 的某种排列连接，长度均为 6。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：s = "wordgoodgoodgoodbestword", words = ["word","good","best","word"]</div>
    <div class="example-output">输出：[]</div>
    <div class="example-explain">需要长度 16 的串联子串，s 中不存在满足条件的子串。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：s = "barfoofoobarthefoobarman", words = ["bar","foo","the"]</div>
    <div class="example-output">输出：[6,9,12]</div>
    <div class="example-explain">下标 6、9、12 分别对应 "foobarthe"、"barthefoo"、"thefoobar"。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>need[w]</code></td><td>map&lt;string,int&gt;</td><td><b>定义</b>：目标单词 w 在 words 中应出现的次数<br><b>维护</b>：不变量，由 words 初始化<br><b>更新</b>：不更新</td></tr>
    <tr><td><code>window[w]</code></td><td>map&lt;string,int&gt;</td><td><b>定义</b>：当前「按单词切分」的滑窗内，单词 w 的出现次数<br><b>维护</b>：随窗口在 s 上按 <code>wordLen</code> 步长滑动而增减<br><b>更新</b>：右端加入单词时 <code>window[w]++</code>；左端移出时 <code>window[w]--</code></td></tr>
    <tr><td><code>valid</code></td><td>int</td><td><b>定义</b>：窗口内已「恰好匹配」need 的单词种类数（<code>window[w] == need[w]</code>）<br><b>维护</b>：每轮后 valid 等于满足精确匹配的单词种类数<br><b>更新</b>：某词计数从 need-1 变 need 时 valid++；从 need 变 need-1 时 valid--</td></tr>
    <tr><td><code>offset</code></td><td>int</td><td><b>定义</b>：当前滑窗在 s 上的起始对齐偏移（0 到 wordLen-1）<br><b>维护</b>：每个 offset 独立跑一遍「按单词步长」的滑窗，覆盖所有可能切分<br><b>更新</b>：外层循环 <code>offset++</code>，内层从 <code>offset</code> 起按 <code>wordLen</code> 步进</td></tr>
    <tr><td><code>left / right</code></td><td>int</td><td><b>定义</b>：当前窗口在 s 中的左右边界（字符下标）<br><b>维护</b>：窗口始终覆盖连续 <code>k</code> 个单词块，总字符长 <code>k × wordLen</code><br><b>更新</b>：<code>right</code> 每次 +wordLen 加入一块；超限时 <code>left</code> 循环 +wordLen 移出</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：枚举 s 中每个起点 i，切出长度 <code>wordLen × |words|</code> 的子串，再判断是否等于 words 的某种排列——要检查所有排列或逐词匹配，复杂度爆炸。</p>
<p class="thinking-step">2. 重复在哪里？每个起点都在重新切词、重新比对。其实合法串联子串的长度固定，且每个单词长度相同，可以按「单词块」而不是单字符来滑窗。</p>
<p class="thinking-step">3. 关键观察：若按字符下标 <code>i</code> 切块，只有 <code>i % wordLen</code> 相同的起点才属于同一套切分方式。所以对 offset = 0..wordLen-1 各跑一遍滑窗即可覆盖全部可能。</p>
<p class="thinking-step">4. 滑窗逻辑类似「最小覆盖子串」：右扩加入一块单词，若某词超量就从左缩；当 <code>valid == len(need)</code> 时，<code>left</code> 即为一个合法串联子串起点。</p>
<p class="thinking-step">5. 若右端切出的块不在 need 中，当前切分方式已不可能继续匹配，直接清空窗口并把 left 跳到 right 之后。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>words</code> 为空或 <code>len(s) &lt; wordLen × wordCount</code>，直接返回空列表</p>
<p class="code-step">2. 统计 <code>need</code>：遍历 words，<code>need[w]++</code>；记 <code>wordLen</code>、<code>wordCount</code></p>
<p class="code-step">3. 对每个 <code>offset ∈ [0, wordLen)</code>：初始化 <code>left = offset</code>、<code>window = {}</code>、<code>valid = 0</code></p>
<p class="code-step">4. <code>right</code> 从 <code>offset</code> 起每次 +wordLen：切出 <code>word = s[right:right+wordLen]</code></p>
<p class="code-step">5. 若 <code>word</code> 不在 need：清空 window、valid=0，<code>left = right + wordLen</code>（整块对齐后重启）</p>
<p class="code-step">6. 否则 <code>window[word]++</code>，循环收缩：若 <code>window[word] &gt; need[word]</code>，移出 left 块并更新 valid，<code>left += wordLen</code></p>
<p class="code-step">7. 若 <code>window[word] == need[word]</code> 则 <code>valid++</code>；当 <code>valid == len(need)</code> 时把 <code>left</code> 记入结果</p>
<p class="code-step">8. 汇总所有 offset 的结果并返回</p>""",
        "code_python": """class Solution:
    def findSubstring(self, s: str, words: list[str]) -> list[int]:
        if not words:
            return []
        word_len = len(words[0])
        word_count = len(words)
        total_len = word_len * word_count
        if len(s) < total_len:
            return []

        need = {}
        for w in words:
            need[w] = need.get(w, 0) + 1

        result = []
        need_types = len(need)

        for offset in range(word_len):
            left = offset
            valid = 0
            window = {}

            right = offset
            while right + word_len <= len(s):
                word = s[right:right + word_len]

                if word not in need:
                    window.clear()
                    valid = 0
                    left = right + word_len
                else:
                    window[word] = window.get(word, 0) + 1
                    while window[word] > need[word]:
                        left_word = s[left:left + word_len]
                        if window[left_word] == need[left_word]:
                            valid -= 1
                        window[left_word] -= 1
                        left += word_len

                    if window[word] == need[word]:
                        valid += 1

                    if valid == need_types:
                        result.append(left)

                right += word_len

        return result""",
        "code_cpp": """class Solution {
public:
    vector<int> findSubstring(string s, vector<string>& words) {
        vector<int> result;
        if (words.empty()) return result;

        int wordLen = words[0].size();
        int wordCount = words.size();
        int totalLen = wordLen * wordCount;
        if (s.size() < totalLen) return result;

        unordered_map<string, int> need;
        for (const string& w : words) need[w]++;

        int needTypes = need.size();

        for (int offset = 0; offset < wordLen; offset++) {
            int left = offset, valid = 0;
            unordered_map<string, int> window;

            for (int right = offset; right + wordLen <= s.size(); right += wordLen) {
                string word = s.substr(right, wordLen);

                if (!need.count(word)) {
                    window.clear();
                    valid = 0;
                    left = right + wordLen;
                } else {
                    window[word]++;
                    while (window[word] > need[word]) {
                        string leftWord = s.substr(left, wordLen);
                        if (window[leftWord] == need[leftWord]) valid--;
                        window[leftWord]--;
                        left += wordLen;
                    }
                    if (window[word] == need[word]) valid++;
                    if (valid == needTypes) result.push_back(left);
                }
            }
        }
        return result;
    }
};
// 时间 O(n × wordLen)，空间 O(m)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 必须对每个 <code>offset ∈ [0, wordLen)</code> 单独滑窗；只从 0 开始会漏掉如 "barfoo" 与 "foobar" 这类不同对齐的合法起点。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> <code>valid</code> 只在 <code>window[w] == need[w]</code> 时 +1，超过 need 不算；收缩时须先判断 <code>== need</code> 再 --，与最小覆盖子串一致。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 遇到不在 need 中的单词块要<strong>整块重置</strong>窗口，并把 left 跳到 right+wordLen，否则脏数据会误报合法起点。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：words 含重复词</div>
    <code>words = ["word","good","best","word"]</code>，需要窗口内 "word" 恰好出现 2 次才算 valid。
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：s 长度不足</div>
    <code>len(s) &lt; wordLen × wordCount → []</code>（无需进入滑窗）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：words 为空</div>
    <code>words = [] → []</code>（按题意通常不会出现，但实现上应直接返回）
</div>""",
    },
    "next-permutation": {
        "type": "双指针",
        "difficulty": "中等",
        "frontend_id": "31",
        "title": "下一个排列",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>整数数组的一个 <strong>排列</strong> 就是将其所有成员以序列或线性顺序排列。</p>
<p>整数数组的 <strong>下一个排列</strong> 是指其整数的下一个字典序更大的排列。更正式地，如果数组的所有排列根据其字典顺序从小到大排列在一个容器中，那么数组的 <strong>下一个排列</strong> 就是在这个有序容器中排在它后面的那个排列。如果不存在下一个更大的排列，那么这个数组必须重排为字典序最小的排列（即，其元素按升序排列）。</p>
<p>给你一个整数数组 <code>nums</code>，找出 <code>nums</code> 的下一个排列。</p>
<p>必须<strong>原地</strong>修改，只允许使用额外常数空间。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [1,2,3]</div>
    <div class="example-output">输出：[1,3,2]</div>
    <div class="example-explain">[1,2,3] 的下一个字典序更大排列是 [1,3,2]。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [3,2,1]</div>
    <div class="example-output">输出：[1,2,3]</div>
    <div class="example-explain">[3,2,1] 已是最大排列，下一个排列为最小排列 [1,2,3]。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：nums = [1,1,5]</div>
    <div class="example-output">输出：[1,5,1]</div>
    <div class="example-explain">将末尾 1 与 5 交换，再反转后缀 [5,1] → [1,5]。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：从右向左第一个满足 <code>nums[i] &lt; nums[i+1]</code> 的下标，即「后缀升序」被打破的位置<br><b>维护</b>：若找不到则当前已是最大排列，需整体反转<br><b>更新</b>：从 <code>n-2</code> 向左扫描，找到第一个「比右边邻居小」的元素</td></tr>
    <tr><td><code>j</code></td><td>int</td><td><b>定义</b>：在 <code>i</code> 右侧后缀中，从右向左第一个满足 <code>nums[j] &gt; nums[i]</code> 的下标<br><b>维护</b>：保证交换后 <code>nums[i]</code> 位置换成「后缀中刚好比它大的最小值」<br><b>更新</b>：从 <code>n-1</code> 向左扫描至 <code>i+1</code>，找到第一个大于 <code>nums[i]</code> 的元素</td></tr>
    <tr><td><code>left / right</code></td><td>int</td><td><b>定义</b>：交换后待反转后缀 <code>nums[i+1..n-1]</code> 的双指针边界<br><b>维护</b>：后缀经交换后仍降序，反转后变为升序，得到「刚好大一点的」最小后缀<br><b>更新</b>：<code>left = i+1</code>，<code>right = n-1</code>，双指针向中间交换直至 <code>left &gt;= right</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：生成所有排列、排序、找当前排列的下一个——能过但 O(n×n!)，完全不可接受。</p>
<p class="thinking-step">2. 重复在哪里？字典序的「下一个」有规律：从右往左看，若后缀是严格降序（如 [3,2,1]），说明没有更大的了，只能回到最小排列。</p>
<p class="thinking-step">3. 关键观察：找第一个 <code>nums[i] &lt; nums[i+1]</code>，说明 <code>i</code> 右侧是降序后缀；要让整体字典序变大，必须增大 <code>nums[i]</code>，且增幅要尽可能小。</p>
<p class="thinking-step">4. 因此在后缀中找刚好比 <code>nums[i]</code> 大的最小元素 <code>nums[j]</code>，交换 <code>nums[i]</code> 与 <code>nums[j]</code>；交换后 <code>i+1</code> 右侧仍是降序，再反转后缀得到升序，即「下一个排列」。</p>
<p class="thinking-step">5. 若找不到这样的 <code>i</code>，说明整个数组降序，直接反转全数组即可得到最小排列；全程原地 O(n) 时间、O(1) 空间。</p>""",
        "code_steps": """<p class="code-step">1. 令 <code>n = len(nums)</code>，从 <code>i = n-2</code> 向左找第一个 <code>nums[i] &lt; nums[i+1]</code></p>
<p class="code-step">2. 若找不到 <code>i</code>（<code>i &lt; 0</code>）：整个数组降序，反转 <code>nums[0..n-1]</code> 后返回</p>
<p class="code-step">3. 从 <code>j = n-1</code> 向左找第一个 <code>nums[j] &gt; nums[i]</code></p>
<p class="code-step">4. 交换 <code>nums[i]</code> 与 <code>nums[j]</code></p>
<p class="code-step">5. 双指针反转后缀 <code>nums[i+1..n-1]</code>（<code>left = i+1</code>，<code>right = n-1</code>，交换并向中间移动）</p>""",
        "code_python": """class Solution:
    def nextPermutation(self, nums: list[int]) -> None:
        n = len(nums)

        # 1. 从右向左找第一个「升序对」的左端 i
        i = n - 2
        while i >= 0 and nums[i] >= nums[i + 1]:
            i -= 1

        if i >= 0:
            # 2. 在后缀中找刚好比 nums[i] 大的元素 j
            j = n - 1
            while nums[j] <= nums[i]:
                j -= 1
            nums[i], nums[j] = nums[j], nums[i]

        # 3. 反转 i+1 到末尾（若 i<0 则反转整个数组）
        left, right = i + 1, n - 1
        while left < right:
            nums[left], nums[right] = nums[right], nums[left]
            left += 1
            right -= 1""",
        "code_cpp": """class Solution {
public:
    void nextPermutation(vector<int>& nums) {
        int n = nums.size();

        // 1. 从右向左找第一个「升序对」的左端 i
        int i = n - 2;
        while (i >= 0 && nums[i] >= nums[i + 1]) {
            i--;
        }

        if (i >= 0) {
            // 2. 在后缀中找刚好比 nums[i] 大的元素 j
            int j = n - 1;
            while (nums[j] <= nums[i]) {
                j--;
            }
            swap(nums[i], nums[j]);
        }

        // 3. 反转 i+1 到末尾（若 i<0 则反转整个数组）
        reverse(nums.begin() + i + 1, nums.end());
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 找 <code>i</code> 的条件是 <code>nums[i] &lt; nums[i+1]</code>（严格小于），不是 <code>&lt;=</code>；相等时不能停，否则重复元素会选错下一个排列。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 找 <code>j</code> 时同样用严格大于 <code>nums[i]</code>；交换后必须<strong>反转后缀</strong>，不能只交换就结束——后缀仍是降序，不反转得不到最小合法后缀。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 当 <code>i &lt; 0</code>（已是最大排列）时，跳过交换步骤，直接反转整个数组；忘记这一步会返回原数组而非最小排列。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单元素</div>
    <code>nums = [1] → [1]</code>（<code>i = -1</code>，反转自身不变）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：已是最大排列</div>
    <code>nums = [3,2,1] → [1,2,3]</code>（找不到 <code>i</code>，整体反转）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：含重复元素</div>
    <code>nums = [1,1,5] → [1,5,1]</code>（<code>i=1, j=2</code>，交换后反转后缀）
</div>""",
    },
    "longest-valid-parentheses": {
        "type": "栈",
        "difficulty": "困难",
        "frontend_id": "32",
        "title": "最长有效括号",
        "time_complexity": "O(n)",
        "space_complexity": "O(n)",
        "description": """<p>给你一个只包含 <code>'('</code> 和 <code>')'</code> 的字符串，找出最长有效（格式正确且连续）括号 <strong>子串</strong> 的长度。</p>
<p>左右括号匹配，即每个左括号都有对应的右括号将其闭合的字符串是格式正确的，比如 <code>"(()())"</code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：s = "(()"</div>
    <div class="example-output">输出：2</div>
    <div class="example-explain">最长有效括号子串是 <code>"()"</code>。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：s = ")()())"</div>
    <div class="example-output">输出：4</div>
    <div class="example-explain">最长有效括号子串是 <code>"()()"</code>。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：s = ""</div>
    <div class="example-output">输出：0</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>stk</code></td><td>list / stack</td><td><b>定义</b>：存放「尚未被匹配的左括号下标」以及作为基准的哨兵下标<br><b>维护</b>：栈顶对应当前有效子串的「左边界前一位」；初始压入 <code>-1</code> 作为全局基准<br><b>更新</b>：遇 <code>'('</code> 压入下标 <code>i</code>；遇 <code>')'</code> 先 <code>pop</code>，栈空则压入 <code>i</code> 重置基准，否则用 <code>i - stk[-1]</code> 更新答案</td></tr>
    <tr><td><code>ans</code></td><td>int</td><td><b>定义</b>：截至目前发现的最长有效括号子串长度<br><b>维护</b>：单调不减，记录全局最优<br><b>更新</b>：每次成功匹配右括号后，计算 <code>i - stk[-1]</code> 并与 <code>ans</code> 取 <code>max</code></td></tr>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：当前扫描到的字符下标<br><b>维护</b>：从左到右依次处理每个括号<br><b>更新</b>：每轮循环 <code>i += 1</code>，根据 <code>s[i]</code> 是左/右括号分支更新栈与答案</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：枚举所有子串，对每个子串用栈或计数判断括号是否有效，取最长——能过但 O(n³) 或 O(n²)，3×10⁴ 的数据会超时。</p>
<p class="thinking-step">2. 重复在哪里？每遇到一个 <code>')'</code>，它只能与「离它最近、尚未匹配」的 <code>'('</code> 配对——又是后进先出；但本题要的是<strong>最长连续有效子串</strong>，不是判断整串是否有效。</p>
<p class="thinking-step">3. 关键转化：栈里不存字符，存<strong>下标</strong>。压入哨兵 <code>-1</code> 表示「有效段起点的前一位」；每次 <code>')'</code> 弹出匹配的 <code>'('</code> 后，当前有效段长度 = <code>当前下标 - 栈顶下标</code>。</p>
<p class="thinking-step">4. 若弹出后栈空，说明这个 <code>')'</code> 无法配对（如开头就是 <code>')'</code>），把它压回栈作为新的「分割点」，后面的有效段从这里重新计算。</p>
<p class="thinking-step">5. 例 <code>")()())"</code>：遇到开头 <code>')'</code> 后栈只剩 <code>[2]</code> 作基准，随后 <code>()</code> 得长度 2，再 <code>()</code> 得长度 4；全程 O(n) 一遍扫描。</p>""",
        "code_steps": """<p class="code-step">1. 初始化 <code>stk = [-1]</code>（哨兵）、<code>ans = 0</code></p>
<p class="code-step">2. 从左到右遍历下标 <code>i</code> 与字符 <code>s[i]</code></p>
<p class="code-step">3. 若 <code>s[i] == '('</code>，将 <code>i</code> 压入栈，等待后续右括号匹配</p>
<p class="code-step">4. 若 <code>s[i] == ')'</code>：先 <code>stk.pop()</code> 弹出待匹配的左括号（或哨兵）</p>
<p class="code-step">5. 弹出后若栈空，说明当前 <code>')'</code> 无法配对，将 <code>i</code> 压栈作为新基准；否则 <code>ans = max(ans, i - stk[-1])</code></p>
<p class="code-step">6. 遍历结束返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def longestValidParentheses(self, s: str) -> int:
        stk = [-1]          # 哨兵：有效段左边界的前一位
        ans = 0
        for i, ch in enumerate(s):
            if ch == '(':
                stk.append(i)
            else:
                stk.pop()   # 匹配掉一个 '(' 或哨兵
                if not stk:
                    stk.append(i)   # 多余的 ')'，作为新分割点
                else:
                    ans = max(ans, i - stk[-1])
        return ans""",
        "code_cpp": """class Solution {
public:
    int longestValidParentheses(string s) {
        vector<int> stk = {-1};  // 哨兵：有效段左边界的前一位
        int ans = 0;
        for (int i = 0; i < (int)s.size(); i++) {
            if (s[i] == '(') {
                stk.push_back(i);
            } else {
                stk.pop_back();  // 匹配掉一个 '(' 或哨兵
                if (stk.empty()) {
                    stk.push_back(i);  // 多余的 ')'，作为新分割点
                } else {
                    ans = max(ans, i - stk.back());
                }
            }
        }
        return ans;
    }
};
// 时间 O(n)，空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 栈里存字符而不是下标：无法计算子串长度，也无法在多余 <code>')'</code> 处设置分割点。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记初始哨兵 <code>-1</code>：第一个完整段 <code>"()"</code> 在 <code>i=1</code> 时栈顶为空，长度会变成 <code>1-0=1</code> 而非 2。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 弹出后栈空时忘记压入当前 <code>i</code>：后续有效段会把前面无法配对的 <code>')'</code> 也算进去，导致长度偏大。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空串</div>
    <code>s = "" → 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：只有左括号</div>
    <code>s = "(()" → 2</code>（末尾多余 <code>'('</code> 留在栈中，不影响已算出的 <code>"()"</code>）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：以右括号开头</div>
        <code>s = ")()())" → 4</code>（开头 <code>')'</code> 触发重置基准，最长段为 <code>"()()"</code>）
</div>""",
    },

    "search-a-2d-matrix": {
        "type": "二分查找",
        "difficulty": "中等",
        "frontend_id": "74",
        "title": "搜索二维矩阵",
        "time_complexity": "O(log(m × n))",
        "space_complexity": "O(1)",
        "description": """<p>给你一个满足下述两条属性的 <code>m × n</code> 整数矩阵：</p>
<ul>
<li>每行中的整数从左到右按非严格递增顺序排列。</li>
<li>每行的第一个整数大于前一行的最后一个整数。</li>
</ul>
<p>给你一个整数 <code>target</code>，如果 <code>target</code> 在矩阵中，返回 <code>true</code>；否则，返回 <code>false</code>。</p>
<p>你必须编写一个时间复杂度为 <code>O(log(m × n))</code> 的解决方案。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：matrix = [[1,3,5,7],[10,11,16,20],[23,30,34,60]], target = 3</div>
    <div class="example-output">输出：true</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：matrix = [[1,3,5,7],[10,11,16,20],[23,30,34,60]], target = 13</div>
    <div class="example-output">输出：false</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>l, r</code></td><td>int</td><td><b>定义</b>：把矩阵看成一维有序数组后，当前二分区间的左右下标，范围 <code>[0, m×n-1]</code><br><b>维护</b>：若 <code>target</code> 存在，其在一维下标必落在 <code>[l, r]</code> 内<br><b>更新</b>：每轮与 <code>mid</code> 处元素比较后，排除左半或右半</td></tr>
    <tr><td><code>mid</code></td><td>int</td><td><b>定义</b>：当前一维下标 <code>(l + r) // 2</code><br><b>维护</b>：对应矩阵元素 <code>matrix[mid // n][mid % n]</code> 处于当前搜索区间正中<br><b>更新</b>：每轮重新计算；若等于 <code>target</code> 直接返回 <code>true</code></td></tr>
    <tr><td><code>row, col</code></td><td>int</td><td><b>定义</b>：<code>row = mid // n</code>、<code>col = mid % n</code>，将一维下标映射回二维坐标<br><b>维护</b>：按行优先展开时，下标 <code>0..n-1</code> 为第一行，<code>n..2n-1</code> 为第二行，依此类推<br><b>更新</b>：仅由当前 <code>mid</code> 与列数 <code>n</code> 推导，每轮随 <code>mid</code> 变化</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：逐格扫描整个矩阵，O(m×n)——能判断是否存在，但题目要求 O(log(m×n))。</p>
<p class="thinking-step">2. 重复在哪里？题目保证「行内升序」且「下一行首元素 &gt; 上一行末元素」，所以若按行从左到右、从上到下依次读，得到的是<strong>一条完整升序序列</strong>，与把矩阵拉平成一维数组等价。</p>
<p class="thinking-step">3. 关键转化：在虚拟一维下标 <code>[0, m×n-1]</code> 上写普通二分；下标 <code>mid</code> 对应元素为 <code>matrix[mid // n][mid % n]</code>，无需真的复制数组。</p>
<p class="thinking-step">4. 例 <code>target = 3</code>：拉平后序列以 1,3,5,7,10,... 开头，二分很快落在下标 1 的 3 上，返回 <code>true</code>；<code>target = 13</code> 落在 11 与 16 之间，区间收缩为空，返回 <code>false</code>。</p>
<p class="thinking-step">5. 每轮排除一半下标，共 O(log(m×n)) 次比较；只用几个整型变量，空间 O(1)。</p>""",
        "code_steps": """<p class="code-step">1. 若矩阵为空，返回 <code>false</code>；令 <code>m = len(matrix)</code>、<code>n = len(matrix[0])</code></p>
<p class="code-step">2. 初始化 <code>l = 0</code>、<code>r = m * n - 1</code></p>
<p class="code-step">3. 当 <code>l &lt;= r</code>：取 <code>mid = (l + r) // 2</code>，<code>val = matrix[mid // n][mid % n]</code></p>
<p class="code-step">4. 若 <code>val == target</code> 返回 <code>true</code>；若 <code>val &lt; target</code> 则 <code>l = mid + 1</code>，否则 <code>r = mid - 1</code></p>
<p class="code-step">5. 循环结束返回 <code>false</code></p>""",
        "code_python": """class Solution:
    def searchMatrix(self, matrix: list[list[int]], target: int) -> bool:
        if not matrix or not matrix[0]:
            return False
        m, n = len(matrix), len(matrix[0])
        l, r = 0, m * n - 1
        while l <= r:
            mid = (l + r) // 2
            val = matrix[mid // n][mid % n]
            if val == target:
                return True
            if val < target:
                l = mid + 1
            else:
                r = mid - 1
        return False""",
        "code_cpp": """class Solution {
public:
    bool searchMatrix(vector<vector<int>>& matrix, int target) {
        if (matrix.empty() || matrix[0].empty()) return false;
        int m = (int)matrix.size(), n = (int)matrix[0].size();
        int l = 0, r = m * n - 1;
        while (l <= r) {
            int mid = l + (r - l) / 2;
            int val = matrix[mid / n][mid % n];
            if (val == target) return true;
            if (val < target)
                l = mid + 1;
            else
                r = mid - 1;
        }
        return false;
    }
};
// 时间 O(log(m×n))，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 下标映射必须用 <code>mid // n</code> 与 <code>mid % n</code>（列数为 <code>n</code>）；误写成 <code>mid // m</code> 会访问错误格子。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 本题矩阵性质是「全局升序拉平」，不能照搬 <a href="https://leetcode.cn/problems/search-a-2d-matrix-ii/">搜索二维矩阵 II</a> 的从右上角「走楼梯」做法当作 log 解；II 题只要求 O(m+n)。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 空矩阵或 <code>matrix[0]</code> 为空时要先判断，否则 <code>m * n - 1</code> 或取列数会出错。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：1×1 且命中</div>
    <code>matrix = [[5]], target = 5 → true</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：1×1 未命中</div>
    <code>matrix = [[5]], target = 3 → false</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：target 小于最小值</div>
    <code>matrix = [[1,3],[10,11]], target = 0 → false</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：target 在最后一格</div>
    <code>matrix = [[1,3,5,7],[10,11,16,20],[23,30,34,60]], target = 60 → true</code>
</div>""",
    },

    "sort-colors": {
        "type": "双指针",
        "difficulty": "中等",
        "frontend_id": "75",
        "title": "颜色分类",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>给定一个包含红色、白色和蓝色、共 <code>n</code> 个元素的数组 <code>nums</code>，<strong>原地</strong>对它们进行排序，使得相同颜色的元素相邻，并按照红色、白色、蓝色顺序排列。</p>
<p>我们使用整数 0、1 和 2 分别表示红色、白色和蓝色。</p>
<p>必须在不使用库内置的 sort 函数的情况下解决这个问题。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [2,0,2,1,1,0]</div>
    <div class="example-output">输出：[0,0,1,1,2,2]</div>
    <div class="example-explain">所有 0 在最前，接着是所有 1，最后是所有 2。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [2,0,1]</div>
    <div class="example-output">输出：[0,1,2]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>p0</code></td><td>int</td><td><b>定义</b>：下一段「待写入 0」的起始下标；恒有 <code>nums[0..p0-1] == 0</code><br><b>维护</b>：初始 <code>p0 = 0</code>；每确认一个 0 就扩展 0 区并右移边界<br><b>更新</b>：当 <code>nums[p1] == 0</code> 时与 <code>nums[p0]</code> 交换，然后 <code>p0 += 1</code></td></tr>
    <tr><td><code>p1</code></td><td>int</td><td><b>定义</b>：当前扫描指针，处理区间 <code>[p1, p2]</code> 内尚未归类的元素<br><b>维护</b>：恒有 <code>nums[p0..p1-1] == 1</code>（1 区紧挨 0 区之后）<br><b>更新</b>：见 <code>nums[p1]</code> 为 0 则换到 <code>p0</code> 并 <code>p0++</code>、<code>p1++</code>；为 1 则仅 <code>p1++</code>；为 2 则与 <code>p2</code> 交换并 <code>p2--</code>（<code>p1</code> 不动，换入元素待再看）</td></tr>
    <tr><td><code>p2</code></td><td>int</td><td><b>定义</b>：下一段「已确定为 2」的左边界；恒有 <code>nums[p2+1..n-1] == 2</code><br><b>维护</b>：初始 <code>p2 = n - 1</code>；扫描过程中 2 不断被换到数组尾部<br><b>更新</b>：当 <code>nums[p1] == 2</code> 时与 <code>nums[p2]</code> 交换，然后 <code>p2 -= 1</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：复制数组后按 0、1、2 计数再写回——O(n) 时间但用了 O(n) 额外空间；或冒泡/选择排序——O(n²)，都不满足「常数空间一趟扫描」的进阶要求。</p>
<p class="thinking-step">2. 重复在哪里？只有三种取值，目标是把数组切成三段 0 | 1 | 2。若用两次扫描：先数出 c0、c1、c2 再按顺序覆写，逻辑清晰且 O(n) 时间 O(1) 空间——可作为基线，但还想再优化成<strong>单趟</strong>。</p>
<p class="thinking-step">3. 荷兰国旗（三指针）：维护 0 区、1 区、2 区的边界。用 <code>p1</code> 从左扫，遇到 0 换到 <code>p0</code> 并扩 0 区；遇到 1 直接归入 1 区；遇到 2 换到 <code>p2</code> 并缩未处理区间——换下来的数可能仍是 0/1/2，所以换 2 时<strong>不能</strong>盲目 <code>p1++</code>。</p>
<p class="thinking-step">4. 例 <code>[2,0,2,1,1,0]</code>：<code>p1</code> 遇 2 与尾部 0 交换得到 <code>[0,0,2,1,1,2]</code>，再处理两个 0 扩 0 区，中间 1 自然落在 <code>p0..p1-1</code>，最后 2 全在右端。</p>
<p class="thinking-step">5. 循环条件 <code>p1 &lt;= p2</code>：当 <code>p1</code> 越过 <code>p2</code> 时三段已划分完毕。每个元素最多被交换常数次，时间 O(n)，仅用三个下标 O(1) 空间。</p>""",
        "code_steps": """<p class="code-step">1. 令 <code>n = len(nums)</code>，<code>p0 = 0</code>、<code>p1 = 0</code>、<code>p2 = n - 1</code></p>
<p class="code-step">2. 当 <code>p1 &lt;= p2</code>：若 <code>nums[p1] == 0</code>，交换 <code>nums[p0]</code> 与 <code>nums[p1]</code>，<code>p0 += 1</code>、<code>p1 += 1</code></p>
<p class="code-step">3. 若 <code>nums[p1] == 1</code>，仅 <code>p1 += 1</code></p>
<p class="code-step">4. 若 <code>nums[p1] == 2</code>，交换 <code>nums[p1]</code> 与 <code>nums[p2]</code>，<code>p2 -= 1</code>（<code>p1</code> 不变）</p>
<p class="code-step">5. 循环结束，<code>nums</code> 已按 0、1、2 有序（函数无返回值，原地修改）</p>""",
        "code_python": """class Solution:
    def sortColors(self, nums: list[int]) -> None:
        p0 = p1 = 0
        p2 = len(nums) - 1
        while p1 <= p2:
            if nums[p1] == 0:
                nums[p0], nums[p1] = nums[p1], nums[p0]
                p0 += 1
                p1 += 1
            elif nums[p1] == 1:
                p1 += 1
            else:
                nums[p1], nums[p2] = nums[p2], nums[p1]
                p2 -= 1""",
        "code_cpp": """class Solution {
public:
    void sortColors(vector<int>& nums) {
        int p0 = 0, p1 = 0, p2 = (int)nums.size() - 1;
        while (p1 <= p2) {
            if (nums[p1] == 0) {
                swap(nums[p0], nums[p1]);
                p0++;
                p1++;
            } else if (nums[p1] == 1) {
                p1++;
            } else {
                swap(nums[p1], nums[p2]);
                p2--;
            }
        }
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 遇到 2 与 <code>p2</code> 交换后<strong>不要</strong> <code>p1++</code>：换到 <code>p1</code> 的可能是 0 或 1，必须下一轮再判断。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 遇到 0 时若只 <code>p1++</code> 不交换、不移动 <code>p0</code>，0 会留在中间，三段 invariant 被破坏。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 循环条件是 <code>p1 &lt;= p2</code> 而非 <code>p1 &lt; n</code>：右端 2 区已归位，继续扫会重复处理已确定的 2。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单元素</div>
    <code>nums = [1] → [1]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：已全部有序</div>
    <code>nums = [0,0,1,1,2,2] → 不变</code>（<code>p1</code> 一路递增，无多余交换）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：逆序三色</div>
    <code>nums = [2,1,0] → [0,1,2]</code>（多次交换仍在一趟内完成）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：全是同一颜色</div>
    <code>nums = [2,2,2] → [2,2,2]</code>（<code>p2</code> 不断左移，<code>p1</code> 始终为 0）
</div>""",
    },

    "search-in-rotated-sorted-array": {
        "type": "二分查找",
        "difficulty": "中等",
        "frontend_id": "33",
        "title": "搜索旋转排序数组",
        "time_complexity": "O(log n)",
        "space_complexity": "O(1)",
        "description": """<p>整数数组 <code>nums</code> 按升序排列，数组中的值 <strong>互不相同</strong>。</p>
<p>在传递给函数之前，<code>nums</code> 在预先未知的某个下标 <code>k</code>（<code>0 &lt;= k &lt; nums.length</code>）上进行了 <strong>向左旋转</strong>，使数组变为 <code>[nums[k], nums[k+1], ..., nums[n-1], nums[0], nums[1], ..., nums[k-1]]</code>。</p>
<p>给你 <strong>旋转后</strong> 的数组 <code>nums</code> 和一个整数 <code>target</code>，如果 <code>nums</code> 中存在这个目标值 <code>target</code>，则返回它的下标，否则返回 <code>-1</code>。你必须设计一个时间复杂度为 <code>O(log n)</code> 的算法。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [4,5,6,7,0,1,2], target = 0</div>
    <div class="example-output">输出：4</div>
    <div class="example-explain"><code>target = 0</code> 在下标 4 处。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [4,5,6,7,0,1,2], target = 3</div>
    <div class="example-output">输出：-1</div>
    <div class="example-explain">数组中不存在 3。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：nums = [1], target = 0</div>
    <div class="example-output">输出：-1</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>l, r</code></td><td>int</td><td><b>定义</b>：当前待搜索区间的左右边界下标<br><b>维护</b>：若 <code>target</code> 存在，其下标始终在 <code>[l, r]</code> 内<br><b>更新</b>：每轮根据哪一半有序、<code>target</code> 是否落在该有序半段，将 <code>l</code> 或 <code>r</code> 收缩一半</td></tr>
    <tr><td><code>mid</code></td><td>int</td><td><b>定义</b>：当前区间中点下标 <code>(l + r) // 2</code><br><b>维护</b>：将区间切成左段 <code>[l, mid]</code> 与右段 <code>[mid+1, r]</code>，其中<strong>至少有一段仍是升序</strong><br><b>更新</b>：每轮二分重新计算；若 <code>nums[mid] == target</code> 直接返回</td></tr>
    <tr><td><code>有序半段判定</code></td><td>bool</td><td><b>定义</b>：用 <code>nums[l] &lt;= nums[mid]</code> 判断左半是否升序，否则右半 <code>[mid+1, r]</code> 升序<br><b>维护</b>：旋转数组任意时刻都只有「断点」一侧无序，另一侧保持原升序<br><b>更新</b>：在有序半段上用普通二分条件 <code>nums[l] &lt;= target &lt; nums[mid]</code> 或 <code>nums[mid] &lt; target &lt;= nums[r]</code> 决定往哪边缩</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：从左到右线性扫描找 <code>target</code>，O(n)——能过但题目明确要求 O(log n)。</p>
<p class="thinking-step">2. 重复在哪里？原数组整体升序，旋转后只是「在某个点切开再拼接」；任意取 <code>mid</code>，左半 <code>[l,mid]</code> 与右半 <code>[mid+1,r]</code> 里<strong>至少有一段仍是严格升序</strong>（另一段可能跨过旋转断点）。</p>
<p class="thinking-step">3. 关键转化：先判断哪一半有序——若 <code>nums[l] &lt;= nums[mid]</code>，左半升序；否则右半升序。再在有序半段上做普通二分：看 <code>target</code> 是否落在这段数值范围内，是则缩到该半段，否则去另一半。</p>
<p class="thinking-step">4. 例 <code>[4,5,6,7,0,1,2], target=0</code>：首轮 <code>mid=3, nums[mid]=7</code>，左半 <code>[4,7]</code> 升序且 0 不在其中，故去右半；次轮右半 <code>[0,1,2]</code> 升序且 0 在内，最终命中下标 4。</p>
<p class="thinking-step">5. 每轮排除一半元素，整体 O(log n)；元素互不相同保证了有序半段的边界判断不会出现 <code>==</code> 歧义。</p>""",
        "code_steps": """<p class="code-step">1. 初始化 <code>l = 0</code>、<code>r = len(nums) - 1</code></p>
<p class="code-step">2. 当 <code>l &lt;= r</code>：取 <code>mid = (l + r) // 2</code>，若 <code>nums[mid] == target</code> 返回 <code>mid</code></p>
<p class="code-step">3. 若 <code>nums[l] &lt;= nums[mid]</code>（左半升序）：若 <code>nums[l] &lt;= target &lt; nums[mid]</code> 则 <code>r = mid - 1</code>，否则 <code>l = mid + 1</code></p>
<p class="code-step">4. 否则（右半升序）：若 <code>nums[mid] &lt; target &lt;= nums[r]</code> 则 <code>l = mid + 1</code>，否则 <code>r = mid - 1</code></p>
<p class="code-step">5. 循环结束返回 <code>-1</code></p>""",
        "code_python": """class Solution:
    def search(self, nums: list[int], target: int) -> int:
        l, r = 0, len(nums) - 1
        while l <= r:
            mid = (l + r) // 2
            if nums[mid] == target:
                return mid
            if nums[l] <= nums[mid]:          # 左半 [l, mid] 升序
                if nums[l] <= target < nums[mid]:
                    r = mid - 1
                else:
                    l = mid + 1
            else:                             # 右半 [mid+1, r] 升序
                if nums[mid] < target <= nums[r]:
                    l = mid + 1
                else:
                    r = mid - 1
        return -1""",
        "code_cpp": """class Solution {
public:
    int search(vector<int>& nums, int target) {
        int l = 0, r = (int)nums.size() - 1;
        while (l <= r) {
            int mid = l + (r - l) / 2;
            if (nums[mid] == target) return mid;
            if (nums[l] <= nums[mid]) {      // 左半 [l, mid] 升序
                if (nums[l] <= target && target < nums[mid])
                    r = mid - 1;
                else
                    l = mid + 1;
            } else {                         // 右半 [mid+1, r] 升序
                if (nums[mid] < target && target <= nums[r])
                    l = mid + 1;
                else
                    r = mid - 1;
            }
        }
        return -1;
    }
};
// 时间 O(log n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 左半有序时用 <code>nums[l] &lt;= target &lt; nums[mid]</code>（右边界不含 <code>mid</code>），右半有序时用 <code>nums[mid] &lt; target &lt;= nums[r]</code>——与已排除的 <code>nums[mid]</code> 对称，避免死循环。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 误判哪一半有序：必须比较 <code>nums[l]</code> 与 <code>nums[mid]</code>，不能只看 <code>nums[mid]</code> 与 <code>nums[r]</code> 的大小关系。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记 <code>nums[mid] == target</code> 的提前返回：虽然范围判断有时也能收敛到 <code>mid</code>，但显式判断更清晰且避免边界遗漏。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单元素且命中</div>
    <code>nums = [1], target = 1 → 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单元素未命中</div>
    <code>nums = [1], target = 0 → -1</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：未旋转（k=0）</div>
    <code>nums = [1,3,5], target = 3 → 1</code>（退化为普通二分，左半始终升序）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：目标在旋转断点附近</div>
    <code>nums = [4,5,6,7,0,1,2], target = 0 → 4</code>（首轮排除左半升序段，次轮在右半升序段命中）
</div>""",
    },

    "search-in-rotated-sorted-array-ii": {
        "type": "二分查找",
        "difficulty": "中等",
        "frontend_id": "81",
        "title": "搜索旋转排序数组 II",
        "time_complexity": "O(log n) 均摊，最坏 O(n)",
        "space_complexity": "O(1)",
        "description": """<p>已知存在一个按<strong>非降序</strong>排列的整数数组 <code>nums</code>，数组中的值<strong>不必互不相同</strong>。</p>
<p>在传递给函数之前，<code>nums</code> 在预先未知的某个下标 <code>k</code>（<code>0 &lt;= k &lt; nums.length</code>）上进行了 <strong>旋转</strong>，使数组变为 <code>[nums[k], nums[k+1], ..., nums[n-1], nums[0], nums[1], ..., nums[k-1]]</code>。</p>
<p>给你 <strong>旋转后</strong> 的数组 <code>nums</code> 和一个整数 <code>target</code>，请你判断 <code>target</code> 是否存在于数组中：存在返回 <code>true</code>，否则返回 <code>false</code>。请尽可能减少操作步骤。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [2,5,6,0,0,1,2], target = 0</div>
    <div class="example-output">输出：true</div>
    <div class="example-explain"><code>0</code> 在数组中出现。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [2,5,6,0,0,1,2], target = 3</div>
    <div class="example-output">输出：false</div>
    <div class="example-explain">数组中不存在 3。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>l, r</code></td><td>int</td><td><b>定义</b>：当前待搜索区间的左右边界<br><b>维护</b>：若 <code>target</code> 存在，至少有一个下标落在 <code>[l, r]</code> 内<br><b>更新</b>：正常二分缩半；或在「三端相等」歧义时同步 <code>l += 1</code>、<code>r -= 1</code> 挤掉无法判定的重复值</td></tr>
    <tr><td><code>mid</code></td><td>int</td><td><b>定义</b>：区间中点 <code>(l + r) // 2</code><br><b>维护</b>：将区间切成左段 <code>[l, mid]</code> 与右段 <code>[mid+1, r]</code>；在非歧义时至少一段仍为非降序<br><b>更新</b>：每轮重算；<code>nums[mid] == target</code> 时立即返回 <code>true</code></td></tr>
    <tr><td><code>歧义收缩</code></td><td>—</td><td><b>定义</b>：当 <code>nums[l] == nums[mid] == nums[r]</code> 时，无法判断哪一半仍保持原非降序<br><b>维护</b>：此时不能安全地丢掉任一半区间，只能排除端点重复值<br><b>更新</b>：<code>l += 1</code> 且 <code>r -= 1</code> 后 <code>continue</code>，进入下一轮</td></tr>
    <tr><td><code>有序半段判定</code></td><td>bool</td><td><b>定义</b>：若 <code>nums[l] &lt;= nums[mid]</code>，认为左半 <code>[l, mid]</code> 非降序；否则右半 <code>[mid+1, r]</code> 非降序<br><b>维护</b>：与 #33 相同，但相等元素会使「严格升序」退化为「非降序」，边界比较用 <code>&lt;=</code><br><b>更新</b>：在有序半段上用 <code>nums[l] &lt;= target &lt; nums[mid]</code> 或 <code>nums[mid] &lt; target &lt;= nums[r]</code> 决定缩哪边</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：从左到右扫一遍看有没有 <code>target</code>，O(n)——能判断存在性，但题目希望尽量快，且与旋转有序结构无关。</p>
<p class="thinking-step">2. 重复在哪里？和 #33 一样，旋转后任意 <code>mid</code> 至少有一半仍是原数组的非降序段；可以在那一半上用二分思想缩区间。但本题允许重复，<code>nums[l] == nums[mid] == nums[r]</code> 时无法区分「左半有序」还是「右半有序」。</p>
<p class="thinking-step">3. 关键转化：先处理三端相等——同时 <code>l++</code>、<code>r--</code>，去掉两个与 <code>mid</code> 同值的端点（它们不可能单独成为唯一答案的判据）。其余情况照 #33：判哪半非降序，再看 <code>target</code> 是否落在该半的数值范围内。</p>
<p class="thinking-step">4. 例 <code>[2,5,6,0,0,1,2], target=0</code>：二分过程中会在右半非降序段 <code>[0,0,1,2]</code> 内命中；若遇到 <code>[1,0,1,1,1], target=0</code> 这类重复密集区间，三端相等分支会线性挤边界，最坏 O(n)。</p>
<p class="thinking-step">5. 返回布尔值：找到任意一个 <code>nums[mid]==target</code> 即可 <code>true</code>，无需记录下标；搜完区间仍无则 <code>false</code>。</p>""",
        "code_steps": """<p class="code-step">1. <code>l = 0</code>，<code>r = len(nums) - 1</code></p>
<p class="code-step">2. 当 <code>l &lt;= r</code>：取 <code>mid</code>，若 <code>nums[mid] == target</code> 返回 <code>true</code></p>
<p class="code-step">3. 若 <code>nums[l] == nums[mid] == nums[r]</code>：<code>l += 1</code>，<code>r -= 1</code>，继续下一轮</p>
<p class="code-step">4. 若 <code>nums[l] &lt;= nums[mid]</code>（左半非降序）：<code>nums[l] &lt;= target &lt; nums[mid]</code> 则 <code>r = mid - 1</code>，否则 <code>l = mid + 1</code></p>
<p class="code-step">5. 否则（右半非降序）：<code>nums[mid] &lt; target &lt;= nums[r]</code> 则 <code>l = mid + 1</code>，否则 <code>r = mid - 1</code></p>
<p class="code-step">6. 循环结束返回 <code>false</code></p>""",
        "code_python": """class Solution:
    def search(self, nums: list[int], target: int) -> bool:
        l, r = 0, len(nums) - 1
        while l <= r:
            mid = (l + r) // 2
            if nums[mid] == target:
                return True
            if nums[l] == nums[mid] == nums[r]:
                l += 1
                r -= 1
                continue
            if nums[l] <= nums[mid]:          # 左半 [l, mid] 非降序
                if nums[l] <= target < nums[mid]:
                    r = mid - 1
                else:
                    l = mid + 1
            else:                             # 右半 [mid+1, r] 非降序
                if nums[mid] < target <= nums[r]:
                    l = mid + 1
                else:
                    r = mid - 1
        return False""",
        "code_cpp": """class Solution {
public:
    bool search(vector<int>& nums, int target) {
        int l = 0, r = (int)nums.size() - 1;
        while (l <= r) {
            int mid = l + (r - l) / 2;
            if (nums[mid] == target) return true;
            if (nums[l] == nums[mid] && nums[mid] == nums[r]) {
                l++;
                r--;
                continue;
            }
            if (nums[l] <= nums[mid]) {      // 左半 [l, mid] 非降序
                if (nums[l] <= target && target < nums[mid])
                    r = mid - 1;
                else
                    l = mid + 1;
            } else {                         // 右半 [mid+1, r] 非降序
                if (nums[mid] < target && target <= nums[r])
                    l = mid + 1;
                else
                    r = mid - 1;
            }
        }
        return false;
    }
};
// 均摊 O(log n)，重复极多时最坏 O(n)；空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 漏掉三端相等分支：直接套 #33 会在 <code>nums[l]==nums[mid]==nums[r]</code> 时误判有序半段，可能错误缩区间导致漏答。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 本题是非降序而非严格升序，左半有序时仍用 <code>target &lt; nums[mid]</code>（不能写成 <code>&lt;=</code>），因为 <code>nums[mid]==target</code> 已在前面返回。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 返回值是布尔型：未找到应返回 <code>false</code>，不要返回 <code>-1</code>；找到一处即可 <code>true</code>，无需继续搜其他重复位置。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单元素命中</div>
    <code>nums = [1], target = 1 → true</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：全数组相同值</div>
    <code>nums = [2,2,2,2], target = 2 → true</code>（大量三端相等，靠缩边界与命中 <code>mid</code>）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：重复值与旋转断点</div>
    <code>nums = [2,5,6,0,0,1,2], target = 0 → true</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：存在相同端点导致歧义</div>
    <code>nums = [1,0,1,1,1], target = 0 → true</code>（需三端相等时 <code>l++/r--</code> 才能继续二分）
</div>""",
    },

    "find-first-and-last-position-of-element-in-sorted-array": {
        "type": "二分查找",
        "difficulty": "中等",
        "frontend_id": "34",
        "title": "在排序数组中查找元素的第一个和最后一个位置",
        "time_complexity": "O(log n)",
        "space_complexity": "O(1)",
        "description": """<p>给你一个按照非递减顺序排列的整数数组 <code>nums</code>，和一个目标值 <code>target</code>。请你找出给定目标值在数组中的开始位置和结束位置。</p>
<p>如果数组中不存在目标值 <code>target</code>，返回 <code>[-1, -1]</code>。</p>
<p>你必须设计并实现时间复杂度为 <code>O(log n)</code> 的算法解决此问题。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [5,7,7,8,8,10], target = 8</div>
    <div class="example-output">输出：[3,4]</div>
    <div class="example-explain"><code>8</code> 首次出现在下标 3，末次出现在下标 4。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [5,7,7,8,8,10], target = 6</div>
    <div class="example-output">输出：[-1,-1]</div>
    <div class="example-explain">数组中不存在 6。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：nums = [], target = 0</div>
    <div class="example-output">输出：[-1,-1]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>l, r</code></td><td>int</td><td><b>定义</b>：当前待搜索区间的左右边界下标<br><b>维护</b>：若 <code>target</code> 存在，其「左边界」或「右边界」始终在 <code>[l, r]</code> 内<br><b>更新</b>：每轮二分根据 <code>nums[mid]</code> 与 <code>target</code> 的关系，将区间收缩一半；命中时按找左/右边界方向继续缩</td></tr>
    <tr><td><code>mid</code></td><td>int</td><td><b>定义</b>：当前区间中点下标 <code>(l + r) // 2</code><br><b>维护</b>：将区间切成左段 <code>[l, mid]</code> 与右段 <code>[mid+1, r]</code><br><b>更新</b>：每轮二分重新计算；若 <code>nums[mid] == target</code> 则记录为候选边界并继续向目标方向搜索</td></tr>
    <tr><td><code>bound</code></td><td>int</td><td><b>定义</b>：当前已找到的候选边界下标，初始为 <code>-1</code><br><b>维护</b>：找左边界时记录最小的等于 <code>target</code> 的下标；找右边界时记录最大的等于 <code>target</code> 的下标<br><b>更新</b>：每当 <code>nums[mid] == target</code> 时更新 <code>bound = mid</code>，并分别令 <code>r = mid - 1</code>（向左找）或 <code>l = mid + 1</code>（向右找）</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：从左到右扫描，遇到 <code>target</code> 记录首次和末次下标，O(n)——能过但题目要求 O(log n)。</p>
<p class="thinking-step">2. 重复在哪里？数组非递减，<code>target</code> 若存在必是一段<strong>连续相等区间</strong>；普通二分只找「任意一个」命中点，无法直接得到首尾。</p>
<p class="thinking-step">3. 关键转化：把问题拆成两次二分——第一次找<strong>左边界</strong>（第一个等于 <code>target</code> 的位置）：命中时仍向左缩 <code>r = mid - 1</code> 并暂存 <code>mid</code>；第二次找<strong>右边界</strong>：命中时向右缩 <code>l = mid + 1</code> 并暂存 <code>mid</code>。</p>
<p class="thinking-step">4. 例 <code>[5,7,7,8,8,10], target=8</code>：找左边界时 <code>mid=2→7</code> 缩右，<code>mid=4→8</code> 记录 4 再缩左得 3；找右边界时从 3 出发最终记录 4。</p>
<p class="thinking-step">5. 两次二分各 O(log n)，总 O(log n)；若左边界为 <code>-1</code> 说明不存在，直接返回 <code>[-1,-1]</code>。</p>""",
        "code_steps": """<p class="code-step">1. 定义辅助函数 <code>find_bound(is_first)</code>：<code>l=0, r=len(nums)-1, bound=-1</code></p>
<p class="code-step">2. 当 <code>l &lt;= r</code>：取 <code>mid</code>；若 <code>nums[mid] == target</code>，令 <code>bound = mid</code>，<code>is_first</code> 则 <code>r = mid - 1</code> 否则 <code>l = mid + 1</code></p>
<p class="code-step">3. 若 <code>nums[mid] &lt; target</code> 则 <code>l = mid + 1</code>，否则 <code>r = mid - 1</code></p>
<p class="code-step">4. 返回 <code>bound</code>；主函数先求左边界 <code>first</code>，若为 <code>-1</code> 返回 <code>[-1,-1]</code></p>
<p class="code-step">5. 再求右边界 <code>last</code>，返回 <code>[first, last]</code></p>""",
        "code_python": """class Solution:
    def searchRange(self, nums: list[int], target: int) -> list[int]:
        def find_bound(is_first: bool) -> int:
            l, r = 0, len(nums) - 1
            bound = -1
            while l <= r:
                mid = (l + r) // 2
                if nums[mid] == target:
                    bound = mid
                    if is_first:
                        r = mid - 1      # 继续向左找更小的左边界
                    else:
                        l = mid + 1      # 继续向右找更大的右边界
                elif nums[mid] < target:
                    l = mid + 1
                else:
                    r = mid - 1
            return bound

        first = find_bound(True)
        if first == -1:
            return [-1, -1]
        last = find_bound(False)
        return [first, last]""",
        "code_cpp": """class Solution {
public:
    vector<int> searchRange(vector<int>& nums, int target) {
        auto findBound = [&](bool isFirst) {
            int l = 0, r = (int)nums.size() - 1, bound = -1;
            while (l <= r) {
                int mid = l + (r - l) / 2;
                if (nums[mid] == target) {
                    bound = mid;
                    if (isFirst)
                        r = mid - 1;     // 向左找左边界
                    else
                        l = mid + 1;     // 向右找右边界
                } else if (nums[mid] < target)
                    l = mid + 1;
                else
                    r = mid - 1;
            }
            return bound;
        };

        int first = findBound(true);
        if (first == -1) return {-1, -1};
        int last = findBound(false);
        return {first, last};
    }
};
// 时间 O(log n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 找左边界时命中后必须 <code>r = mid - 1</code>（不是 <code>l = mid + 1</code>），找右边界时命中后必须 <code>l = mid + 1</code>——方向搞反会得到错误边界。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 命中时不能直接 <code>return mid</code>：数组中可能有多个 <code>target</code>，需要继续向目标方向搜索才能拿到真正的首尾。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 空数组 <code>nums = []</code> 时 <code>r = -1</code>，循环不进入、<code>bound</code> 保持 <code>-1</code>，应直接返回 <code>[-1,-1]</code> 而非越界访问。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空数组</div>
    <code>nums = [], target = 0 → [-1,-1]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：目标不存在</div>
    <code>nums = [5,7,7,8,8,10], target = 6 → [-1,-1]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：全数组均为 target</div>
    <code>nums = [2,2,2,2], target = 2 → [0,3]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：仅一个 target</div>
    <code>nums = [1,2,3], target = 2 → [1,1]</code>（左边界与右边界相同）
</div>""",
    },

    "search-insert-position": {
        "type": "二分查找",
        "difficulty": "简单",
        "frontend_id": "35",
        "title": "搜索插入位置",
        "time_complexity": "O(log n)",
        "space_complexity": "O(1)",
        "description": """<p>给定一个排序数组和一个目标值，在数组中找到目标值，并返回其索引。如果目标值不存在于数组中，返回它将会被按顺序插入的位置。</p>
<p>请必须使用时间复杂度为 <code>O(log n)</code> 的算法。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [1,3,5,6], target = 5</div>
    <div class="example-output">输出：2</div>
    <div class="example-explain"><code>5</code> 已存在于下标 2。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [1,3,5,6], target = 2</div>
    <div class="example-output">输出：1</div>
    <div class="example-explain"><code>2</code> 不存在，应插入到下标 1（在 1 与 3 之间）。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：nums = [1,3,5,6], target = 7</div>
    <div class="example-output">输出：4</div>
    <div class="example-explain"><code>7</code> 大于所有元素，应插入到末尾下标 4。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>l, r</code></td><td>int</td><td><b>定义</b>：当前待搜索区间的左右边界下标<br><b>维护</b>：答案下标（命中位置或插入位置）始终在 <code>[l, r+1]</code> 对应的搜索范围内<br><b>更新</b>：每轮根据 <code>nums[mid]</code> 与 <code>target</code> 的大小关系，将区间收缩一半</td></tr>
    <tr><td><code>mid</code></td><td>int</td><td><b>定义</b>：当前区间中点下标 <code>(l + r) // 2</code><br><b>维护</b>：将区间切成左段 <code>[l, mid]</code> 与右段 <code>[mid+1, r]</code><br><b>更新</b>：每轮二分重新计算；若 <code>nums[mid] == target</code> 直接返回 <code>mid</code></td></tr>
    <tr><td><code>插入位置 l</code></td><td>int</td><td><b>定义</b>：循环结束后 <code>l</code> 指向「第一个 <code>&gt;= target</code> 的元素下标」，即 lower bound<br><b>维护</b>：数组升序且无重复，<code>l</code> 左侧元素均 <code>&lt; target</code>，右侧（含 <code>l</code>）均 <code>&gt;= target</code><br><b>更新</b>：当 <code>nums[mid] &lt; target</code> 时令 <code>l = mid + 1</code>，否则令 <code>r = mid - 1</code>；未命中时返回 <code>l</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：从左到右扫描，遇到 <code>target</code> 就返回下标，否则找到第一个比 <code>target</code> 大的位置——O(n)，但题目要求 O(log n)。</p>
<p class="thinking-step">2. 重复在哪里？数组<strong>升序且无重复</strong>，任意时刻「答案」要么是 <code>target</code> 的下标，要么是第一个 <code>&gt;= target</code> 的位置——这和普通二分查找的「排除一半」结构完全一致。</p>
<p class="thinking-step">3. 关键转化：用标准二分维护 <code>[l, r]</code>；<code>nums[mid] == target</code> 直接返回；<code>nums[mid] &lt; target</code> 则答案在右半 <code>l = mid + 1</code>，否则在左半 <code>r = mid - 1</code>。循环结束时 <code>l</code> 就是插入位置（lower bound）。</p>
<p class="thinking-step">4. 例 <code>[1,3,5,6], target=2</code>：首轮 <code>mid=1, nums[mid]=3 &gt; 2</code> 缩左；次轮 <code>mid=0, nums[mid]=1 &lt; 2</code> 令 <code>l=1</code>；循环结束返回 <code>l=1</code>。</p>
<p class="thinking-step">5. 每轮排除一半，O(log n)；也可理解为在升序数组上求 <code>lower_bound(target)</code>，命中与未命中统一由 <code>l</code> 表达。</p>""",
        "code_steps": """<p class="code-step">1. 初始化 <code>l = 0</code>、<code>r = len(nums) - 1</code></p>
<p class="code-step">2. 当 <code>l &lt;= r</code>：取 <code>mid = (l + r) // 2</code>，若 <code>nums[mid] == target</code> 返回 <code>mid</code></p>
<p class="code-step">3. 若 <code>nums[mid] &lt; target</code>，则 <code>l = mid + 1</code>（答案在右半）</p>
<p class="code-step">4. 否则 <code>r = mid - 1</code>（答案在左半或就是 <code>mid</code> 左侧的插入位）</p>
<p class="code-step">5. 循环结束返回 <code>l</code>（第一个 <code>&gt;= target</code> 的下标，即插入位置）</p>""",
        "code_python": """class Solution:
    def searchInsert(self, nums: list[int], target: int) -> int:
        l, r = 0, len(nums) - 1
        while l <= r:
            mid = (l + r) // 2
            if nums[mid] == target:
                return mid
            if nums[mid] < target:
                l = mid + 1          # target 在右半
            else:
                r = mid - 1          # target 在左半或应插在此处
        return l                       # lower bound：第一个 >= target 的下标""",
        "code_cpp": """class Solution {
public:
    int searchInsert(vector<int>& nums, int target) {
        int l = 0, r = (int)nums.size() - 1;
        while (l <= r) {
            int mid = l + (r - l) / 2;
            if (nums[mid] == target) return mid;
            if (nums[mid] < target)
                l = mid + 1;         // target 在右半
            else
                r = mid - 1;         // target 在左半或应插在此处
        }
        return l;                    // lower bound
    }
};
// 时间 O(log n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 未命中时必须返回 <code>l</code> 而不是 <code>r</code>：循环结束时 <code>l</code> 是第一个 <code>&gt;= target</code> 的位置，<code>r</code> 会落在其左侧。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> <code>target</code> 大于所有元素时，<code>l</code> 会增至 <code>len(nums)</code>（如示例 3 返回 4），不要误以为越界——这正是「插入末尾」的正确答案。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 与 #34 找左右边界不同，本题元素无重复，命中时可直接 <code>return mid</code>，无需继续向两侧搜索。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：目标命中</div>
    <code>nums = [1,3,5,6], target = 5 → 2</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：插入中间</div>
    <code>nums = [1,3,5,6], target = 2 → 1</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：插入末尾</div>
    <code>nums = [1,3,5,6], target = 7 → 4</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：插入开头</div>
    <code>nums = [1,3,5,6], target = 0 → 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：单元素数组</div>
    <code>nums = [1], target = 0 → 0</code>；<code>nums = [1], target = 2 → 1</code>
</div>""",
    },

    "valid-sudoku": {
        "type": "哈希表",
        "difficulty": "中等",
        "frontend_id": "36",
        "title": "有效的数独",
        "time_complexity": "O(1)",
        "space_complexity": "O(1)",
        "description": """<p>请你判断一个 <code>9×9</code> 的数独是否有效。只需要<strong>根据以下规则</strong>，验证已经填入的数字是否有效即可。</p>
<ol>
<li>数字 <code>1-9</code> 在每一行只能出现一次。</li>
<li>数字 <code>1-9</code> 在每一列只能出现一次。</li>
<li>数字 <code>1-9</code> 在每一个以粗实线分隔的 <code>3×3</code> 宫内只能出现一次。</li>
</ol>
<p><strong>注意：</strong>一个有效的数独（部分已被填充）不一定是可解的；只需验证已填数字是否违反规则；空白格用 <code>'.'</code> 表示。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：board =
[["5","3",".",".","7",".",".",".","."]
,["6",".",".","1","9","5",".",".","."]
,[".","9","8",".",".",".",".","6","."]
,["8",".",".",".","6",".",".",".","3"]
,["4",".",".","8",".","3",".",".","1"]
,["7",".",".",".","2",".",".",".","6"]
,[".","6",".",".",".",".","2","8","."]
,[".",".",".","4","1","9",".",".","5"]
,[".",".",".",".","8",".",".","7","9"]]</div>
    <div class="example-output">输出：true</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：board =
[["8","3",".",".","7",".",".",".","."]
,["6",".",".","1","9","5",".",".","."]
,[".","9","8",".",".",".",".","6","."]
,["8",".",".",".","6",".",".",".","3"]
,["4",".",".","8",".","3",".",".","1"]
,["7",".",".",".","2",".",".",".","6"]
,[".","6",".",".",".",".","2","8","."]
,[".",".",".","4","1","9",".",".","5"]
,[".",".",".",".","8",".",".","7","9"]]</div>
    <div class="example-output">输出：false</div>
    <div class="example-explain">左上角 <code>3×3</code> 宫内有两个 <code>8</code>，违反宫格规则。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>rows[i]</code></td><td>set&lt;char&gt; × 9</td><td><b>定义</b>：第 <code>i</code> 行已出现过的数字集合<br><b>维护</b>：扫描到 <code>(i,j)</code> 时，<code>rows[i]</code> 恰好包含该行 <code>j</code> 左侧及当前格的所有非空数字<br><b>更新</b>：遇到数字 <code>c</code> 时，若 <code>c in rows[i]</code> 则非法，否则 <code>rows[i].add(c)</code></td></tr>
    <tr><td><code>cols[j]</code></td><td>set&lt;char&gt; × 9</td><td><b>定义</b>：第 <code>j</code> 列已出现过的数字集合<br><b>维护</b>：与行对称，保证列内 <code>1-9</code> 不重复<br><b>更新</b>：同上，重复则返回 <code>false</code>，否则加入集合</td></tr>
    <tr><td><code>boxes[b]</code></td><td>set&lt;char&gt; × 9</td><td><b>定义</b>：第 <code>b</code> 个 <code>3×3</code> 宫格已出现过的数字集合，<code>b = (i//3)*3 + j//3</code><br><b>维护</b>：每个宫格独立维护，与行、列约束并行检查<br><b>更新</b>：若 <code>c in boxes[b]</code> 则非法，否则 <code>boxes[b].add(c)</code></td></tr>
    <tr><td><code>c = board[i][j]</code></td><td>char</td><td><b>定义</b>：当前格字符，<code>'.'</code> 表示空白<br><b>维护</b>：仅对 <code>'1'..'9'</code> 执行去重检查，空白格直接跳过<br><b>更新</b>：双重循环逐格推进，每遇到一个数字同时查行、列、宫三套集合</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：对每个已填数字，分别检查它所在行、列、<code>3×3</code> 宫有没有重复——每格要扫最多 9 个邻居，整体约 O(81×9)，虽能过但重复劳动多。</p>
<p class="thinking-step">2. 重复在哪里？每往右/往下扫一格，其实只是在问：「这个数字在我<strong>已经看过的</strong>同行/同列/同宫里出现过吗？」——本质是<strong>集合查重</strong>，不必每次重新遍历整行整列。</p>
<p class="thinking-step">3. 关键转化：开 9 个行集合、9 个列集合、9 个宫集合；扫到 <code>(i,j)</code> 的数字 <code>c</code> 时，算宫号 <code>b=(i//3)*3+j//3</code>，若 <code>c</code> 已在 <code>rows[i]/cols[j]/boxes[b]</code> 任一集合中则立即 <code>false</code>，否则三处都加入 <code>c</code>。</p>
<p class="thinking-step">4. 例 2 左上角宫：先记入 <code>8,3</code>，再扫到第二个 <code>8</code> 时 <code>boxes[0]</code> 已有 <code>8</code>，直接判无效——不必解完整数独。</p>
<p class="thinking-step">5. 棋盘固定 <code>9×9</code>，最多 81 格、每格 O(1) 查集合，总复杂度 O(1)；空间也是 27 个小集合的常数级。</p>""",
        "code_steps": """<p class="code-step">1. 初始化 <code>rows, cols, boxes</code> 为 9 个空集合</p>
<p class="code-step">2. 双重循环遍历每个格子 <code>(i, j)</code></p>
<p class="code-step">3. 若 <code>board[i][j] == '.'</code> 跳过；否则令 <code>c = board[i][j]</code>，<code>b = (i//3)*3 + j//3</code></p>
<p class="code-step">4. 若 <code>c</code> 已在 <code>rows[i]</code>、<code>cols[j]</code> 或 <code>boxes[b]</code> 中，返回 <code>false</code></p>
<p class="code-step">5. 否则将 <code>c</code> 同时加入三个集合；全部扫完返回 <code>true</code></p>""",
        "code_python": """class Solution:
    def isValidSudoku(self, board: list[list[str]]) -> bool:
        rows = [set() for _ in range(9)]
        cols = [set() for _ in range(9)]
        boxes = [set() for _ in range(9)]
        for i in range(9):
            for j in range(9):
                c = board[i][j]
                if c == '.':
                    continue
                b = (i // 3) * 3 + j // 3
                if c in rows[i] or c in cols[j] or c in boxes[b]:
                    return False
                rows[i].add(c)
                cols[j].add(c)
                boxes[b].add(c)
        return True""",
        "code_cpp": """class Solution {
public:
    bool isValidSudoku(vector<vector<char>>& board) {
        vector<unordered_set<char>> rows(9), cols(9), boxes(9);
        for (int i = 0; i < 9; i++) {
            for (int j = 0; j < 9; j++) {
                char c = board[i][j];
                if (c == '.') continue;
                int b = (i / 3) * 3 + j / 3;
                if (rows[i].count(c) || cols[j].count(c) || boxes[b].count(c))
                    return false;
                rows[i].insert(c);
                cols[j].insert(c);
                boxes[b].insert(c);
            }
        }
        return true;
    }
};
// 时间 O(1)，空间 O(1)（棋盘规模固定）""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 宫格编号公式写错：应是 <code>(i//3)*3 + j//3</code>，不是 <code>i//3 + j//3</code> 或 <code>(i%3)*3 + j%3</code> 的误用。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 本题只<strong>验证合法性</strong>，不要求可解；看到矛盾直接 <code>false</code>，不要尝试回溯填数。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 字符类型是 <code>'1'..'9'</code> 和 <code>'.'</code>，不要当成 int；空白格必须跳过，否则会把 <code>'.'</code> 当数字处理。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：全空白盘</div>
    <code>board 全是 '.' → true</code>（无冲突可判）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：行内重复</div>
    <code>同一行两个 '5' → false</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：宫内重复（示例 2）</div>
    <code>左上角 3×3 宫两个 '8' → false</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：列内重复</div>
    <code>同一列两个 '7' → false</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：合法但不可解</div>
    <code>已填数字互不冲突即可返回 true</code>，不要求能填满全盘
</div>""",
    },

    "sudoku-solver": {
        "type": "回溯",
        "difficulty": "困难",
        "frontend_id": "37",
        "title": "解数独",
        "time_complexity": "O(9^m)",
        "space_complexity": "O(m)（递归栈，m 为空格数）",
        "description": """<p>编写一个程序，通过填充空格来解决数独问题。</p>
<p>数独的解法需<strong>遵循如下规则</strong>：</p>
<ol>
<li>数字 <code>1-9</code> 在每一行只能出现一次。</li>
<li>数字 <code>1-9</code> 在每一列只能出现一次。</li>
<li>数字 <code>1-9</code> 在每一个以粗实线分隔的 <code>3×3</code> 宫内只能出现一次。</li>
</ol>
<p>数独部分空格内已填入了数字，空白格用 <code>'.'</code> 表示。题目数据<strong>保证</strong>输入数独仅有一个解。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：board =
[["5","3",".",".","7",".",".",".","."]
,["6",".",".","1","9","5",".",".","."]
,[".","9","8",".",".",".",".","6","."]
,["8",".",".",".","6",".",".",".","3"]
,["4",".",".","8",".","3",".",".","1"]
,["7",".",".",".","2",".",".",".","6"]
,[".","6",".",".",".",".","2","8","."]
,[".",".",".","4","1","9",".",".","5"]
,[".",".",".",".","8",".",".","7","9"]]</div>
    <div class="example-output">输出：
[["5","3","4","6","7","8","9","1","2"]
,["6","7","2","1","9","5","3","4","8"]
,["1","9","8","3","4","2","5","6","7"]
,["8","5","9","7","6","1","4","2","3"]
,["4","2","6","8","5","3","7","9","1"]
,["7","1","3","9","2","4","8","5","6"]
,["9","6","1","5","3","7","2","8","4"]
,["2","8","7","4","1","9","6","3","5"]
,["3","4","5","2","8","6","1","7","9"]]</div>
    <div class="example-explain">按行、列、宫三条规则填满所有 <code>'.'</code>，得到唯一解。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>rows[i]</code></td><td>set&lt;char&gt; × 9</td><td><b>定义</b>：第 <code>i</code> 行已占用的数字集合<br><b>维护</b>：回溯过程中，<code>rows[i]</code> 始终等于当前盘上第 <code>i</code> 行所有非空格数字<br><b>更新</b>：在 <code>(r,c)</code> 填入 <code>d</code> 时 <code>rows[r].add(d)</code>；撤销时 <code>rows[r].remove(d)</code></td></tr>
    <tr><td><code>cols[j]</code></td><td>set&lt;char&gt; × 9</td><td><b>定义</b>：第 <code>j</code> 列已占用的数字集合<br><b>维护</b>：与行对称，保证列内 <code>1-9</code> 不重复<br><b>更新</b>：填数时加入、回溯时移除，与 <code>rows</code> 同步</td></tr>
    <tr><td><code>boxes[b]</code></td><td>set&lt;char&gt; × 9</td><td><b>定义</b>：第 <code>b</code> 个 <code>3×3</code> 宫已占用的数字，<code>b = (r//3)*3 + c//3</code><br><b>维护</b>：与行、列约束并行，任意时刻三套集合互不矛盾<br><b>更新</b>：尝试数字 <code>d</code> 前查 <code>d not in boxes[b]</code>；填入/撤销与行列一致</td></tr>
    <tr><td><code>(r, c)</code></td><td>int, int</td><td><b>定义</b>：当前待填空格坐标，按行优先扫描得到<br><b>维护</b>：每轮递归只处理一个空格，填完递归下一格，失败则换数字或回溯<br><b>更新</b>：<code>find_empty()</code> 返回下一个 <code>'.'</code> 的位置；无空格时回溯成功终止</td></tr>
    <tr><td><code>d</code></td><td>char</td><td><b>定义</b>：当前尝试填入的数字 <code>'1'..'9'</code><br><b>维护</b>：仅当 <code>d</code> 不在 <code>rows[r]/cols[c]/boxes[b]</code> 时才合法<br><b>更新</b>：合法则写入 <code>board[r][c]=d</code> 并递归；子调用失败则撤销并试下一个 <code>d</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：统计空格数 <code>m</code>，对每个空格枚举 <code>1-9</code>，共 <code>9^m</code> 种组合，再逐个检查行、列、宫是否合法——思路对，但无效组合占绝大多数。</p>
<p class="thinking-step">2. 重复在哪里？每填一格，子问题变成「在<strong>当前已填前缀</strong>上继续填下一个空格」；很多分支在填到一半时就会因行/列/宫冲突而注定失败，却还要把后面空格全部试完。</p>
<p class="thinking-step">3. 关键转化：用与 #36 相同的 <code>rows/cols/boxes</code> 三套集合做 O(1) 合法性判断；DFS 找到下一个 <code>'.'</code>，依次尝试 <code>1-9</code>，能放就递归，子树无解立刻撤销换数字——经典回溯剪枝。</p>
<p class="thinking-step">4. 例 1 第一格空格 <code>(0,2)</code>：先试 <code>'1'</code> 会与同行 <code>'3'</code> 冲突被剪枝，最终找到 <code>'4'</code> 合法后深入下一空格；任一路径走不通就回退改选。</p>
<p class="thinking-step">5. 题目保证唯一解，找到第一个完整合法填法即可返回；最坏 <code>O(9^m)</code>，剪枝后远好于全枚举；递归深度 ≤ 空格数 <code>m ≤ 81</code>。</p>""",
        "code_steps": """<p class="code-step">1. 初始化 <code>rows, cols, boxes</code> 三套集合，扫描初始盘把已有数字登记进去</p>
<p class="code-step">2. 定义 <code>find_empty()</code>：按行优先找第一个 <code>board[r][c]=='.'</code>，返回坐标；找不到说明已解完</p>
<p class="code-step">3. 定义 <code>backtrack()</code>：调用 <code>find_empty()</code>，无空格则返回 <code>True</code></p>
<p class="code-step">4. 对当前空格 <code>(r,c)</code>，令 <code>b=(r//3)*3+c//3</code>，依次尝试 <code>d='1'..'9'</code></p>
<p class="code-step">5. 若 <code>d</code> 不在三套集合中：写入 <code>board</code> 并更新集合 → 递归 <code>backtrack()</code> → 成功则返回 <code>True</code>，否则撤销填数和集合</p>
<p class="code-step">6. 九个数都失败则返回 <code>False</code>；从 <code>backtrack()</code> 启动，解直接写回原 <code>board</code></p>""",
        "code_python": """class Solution:
    def solveSudoku(self, board: list[list[str]]) -> None:
        rows = [set() for _ in range(9)]
        cols = [set() for _ in range(9)]
        boxes = [set() for _ in range(9)]
        for i in range(9):
            for j in range(9):
                c = board[i][j]
                if c != '.':
                    b = (i // 3) * 3 + j // 3
                    rows[i].add(c)
                    cols[j].add(c)
                    boxes[b].add(c)

        def find_empty() -> tuple[int, int] | None:
            for i in range(9):
                for j in range(9):
                    if board[i][j] == '.':
                        return i, j
            return None

        def backtrack() -> bool:
            pos = find_empty()
            if pos is None:
                return True
            r, c = pos
            b = (r // 3) * 3 + c // 3
            for d in map(str, range(1, 10)):
                if d in rows[r] or d in cols[c] or d in boxes[b]:
                    continue
                board[r][c] = d
                rows[r].add(d)
                cols[c].add(d)
                boxes[b].add(d)
                if backtrack():
                    return True
                board[r][c] = '.'
                rows[r].remove(d)
                cols[c].remove(d)
                boxes[b].remove(d)
            return False

        backtrack()""",
        "code_cpp": """class Solution {
public:
    void solveSudoku(vector<vector<char>>& board) {
        vector<unordered_set<char>> rows(9), cols(9), boxes(9);
        for (int i = 0; i < 9; i++) {
            for (int j = 0; j < 9; j++) {
                char c = board[i][j];
                if (c == '.') continue;
                int b = (i / 3) * 3 + j / 3;
                rows[i].insert(c);
                cols[j].insert(c);
                boxes[b].insert(c);
            }
        }

        function<bool()> backtrack = [&]() -> bool {
            int r = -1, c = -1;
            for (int i = 0; i < 9; i++) {
                for (int j = 0; j < 9; j++) {
                    if (board[i][j] == '.') { r = i; c = j; break; }
                }
                if (r != -1) break;
            }
            if (r == -1) return true;

            int b = (r / 3) * 3 + c / 3;
            for (char d = '1'; d <= '9'; d++) {
                if (rows[r].count(d) || cols[c].count(d) || boxes[b].count(d))
                    continue;
                board[r][c] = d;
                rows[r].insert(d);
                cols[c].insert(d);
                boxes[b].insert(d);
                if (backtrack()) return true;
                board[r][c] = '.';
                rows[r].erase(d);
                cols[c].erase(d);
                boxes[b].erase(d);
            }
            return false;
        };

        backtrack();
    }
};
// 最坏 O(9^m)，m 为空格数；空间 O(m) 递归栈""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 回溯不撤销：填入数字后递归失败，必须把 <code>board[r][c]</code> 还原为 <code>'.'</code> 并从三套集合中 <code>remove</code>，否则污染兄弟分支。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 宫格编号公式写错：应是 <code>(r//3)*3 + c//3</code>，与 #36 有效数独相同。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 返回值误用：函数签名是 <code>void</code>，解直接写回 <code>board</code>，不要 <code>return board</code>；找到解后立刻返回，不必继续搜索其他可能（题目保证唯一解）。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：接近填满的盘</div>
    <code>仅剩 1-2 个 '.' → 回溯深度极浅，几乎 O(1)</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：空格较多</div>
    <code>初始盘大量 '.' → 依赖剪枝，暴力 9^m 不可接受</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：字符类型</div>
    <code>board 存 '1'..'9' 和 '.' 字符，不是 int</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：唯一解保证</div>
    <code>找到第一个完整合法填法即可停止</code>，无需枚举所有解
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：示例 1 全盘</div>
    <code>按题面输入应得到唯一输出矩阵</code>，修改原 board 而非返回新数组
</div>""",
    },

    "count-and-say": {
        "type": "字符串模拟",
        "difficulty": "中等",
        "frontend_id": "38",
        "title": "外观数列",
        "time_complexity": "O(L)（L 为各轮字符串长度之和，n≤30 时可控）",
        "space_complexity": "O(L)（存放当前轮与下一轮字符串）",
        "description": """<p>「外观数列」是一个数位字符串序列，由递归公式定义：</p>
<ul>
<li><code>countAndSay(1) = "1"</code></li>
<li><code>countAndSay(n)</code> 是 <code>countAndSay(n-1)</code> 的<strong>行程长度编码</strong>（RLE）。</li>
</ul>
<p>行程长度编码将每个<strong>最大连续相同字符组</strong>替换为「组长度 + 该字符」。例如 <code>"3322251"</code> 编码为 <code>"23321511"</code>（<code>"33"→"23"</code>，<code>"222"→"32"</code>，<code>"5"→"15"</code>，<code>"1"→"11"</code>）。</p>
<p>给定整数 <code>n</code>，返回外观数列的第 <code>n</code> 项。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：n = 4</div>
    <div class="example-output">输出："1211"</div>
    <div class="example-explain">
        <code>countAndSay(1) = "1"</code><br>
        <code>countAndSay(2) = "1" 的 RLE = "11"</code><br>
        <code>countAndSay(3) = "11" 的 RLE = "21"</code><br>
        <code>countAndSay(4) = "21" 的 RLE = "1211"</code>
    </div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：n = 1</div>
    <div class="example-output">输出："1"</div>
    <div class="example-explain">基本情况，无需编码。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>cur</code></td><td>str</td><td><b>定义</b>：当前轮的外观数列字符串，初始为 <code>"1"</code><br><b>维护</b>：每完成一轮 RLE 编码后，<code>cur</code> 被替换为新生成的字符串<br><b>更新</b>：外层循环执行 <code>n-1</code> 次后，<code>cur</code> 即为第 <code>n</code> 项答案</td></tr>
    <tr><td><code>nxt</code></td><td>str / StringBuilder</td><td><b>定义</b>：对 <code>cur</code> 做一轮行程长度编码后得到的新串<br><b>维护</b>：每轮编码前清空，扫描 <code>cur</code> 时逐段追加 <code>计数+字符</code><br><b>更新</b>：一轮扫描结束后令 <code>cur = nxt</code>，进入下一轮</td></tr>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：在 <code>cur</code> 上的扫描指针，指向当前连续段的起始位置<br><b>维护</b>：每处理完一段相同字符后，跳到该段末尾的下一位<br><b>更新</b>：内层 <code>while i &lt; len(cur)</code> 循环推进；段长由 <code>j</code> 探测得到</td></tr>
    <tr><td><code>j</code></td><td>int</td><td><b>定义</b>：从 <code>i</code> 出发，向右延伸直到字符与 <code>cur[i]</code> 不同<br><b>维护</b>：<code>cnt = j - i</code> 即为当前连续段长度<br><b>更新</b>：将 <code>str(cnt) + cur[i]</code> 追加到 <code>nxt</code> 后，令 <code>i = j</code></td></tr>
  <tr><td><code>cnt</code></td><td>int</td><td><b>定义</b>：以 <code>cur[i]</code> 为首的连续相同字符个数<br><b>维护</b>：由双指针 <code>i, j</code> 一次 O(段长) 统计，每段只算一次<br><b>更新</b>：编码为十进制数字字符串拼在字符前，如 <code>3</code> 个 <code>'2'</code> → <code>"32"</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：按定义递归 <code>countAndSay(n-1)</code> 再对其做 RLE——逻辑对，但每层都重新从头编码，函数调用栈深 <code>n</code>，且中间串反复构造。</p>
<p class="thinking-step">2. 重复在哪里？无论递归还是迭代，核心子问题都是「给定字符串 <code>s</code>，输出它的行程长度编码」；第 <code>k</code> 项只依赖第 <code>k-1</code> 项，与更早项无关。</p>
<p class="thinking-step">3. 关键转化：迭代维护 <code>cur</code>，从 <code>"1"</code> 出发做 <code>n-1</code> 轮编码；每轮用双指针扫描 <code>cur</code>，数清连续相同字符后追加 <code>计数+字符</code> 到 <code>nxt</code>。</p>
<p class="thinking-step">4. 手推 <code>n=4</code>：<code>"1"→"11"→"21"→"1211"</code>。第三轮读 <code>"21"</code>：先 <code>1</code> 个 <code>'2'</code> 得 <code>"12"</code>，再 <code>1</code> 个 <code>'1'</code> 得 <code>"11"</code>，合并 <code>"1211"</code>。</p>
<p class="thinking-step">5. <code>n=1</code> 直接返回 <code>"1"</code>，循环 0 次；<code>n≤30</code> 时串长可控，双指针每轮总扫描长度等于当前串长，整体可行。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>n == 1</code>，直接返回 <code>"1"</code></p>
<p class="code-step">2. 令 <code>cur = "1"</code>，准备执行 <code>n-1</code> 轮编码</p>
<p class="code-step">3. 每轮初始化空串 <code>nxt</code>，双指针 <code>i = 0</code> 扫描 <code>cur</code></p>
<p class="code-step">4. 固定 <code>ch = cur[i]</code>，令 <code>j = i</code> 向右扩直到 <code>cur[j] != ch</code>，<code>cnt = j - i</code></p>
<p class="code-step">5. 将 <code>str(cnt) + ch</code> 追加到 <code>nxt</code>，<code>i = j</code> 处理下一段</p>
<p class="code-step">6. 一轮结束 <code>cur = nxt</code>；全部轮次完成后返回 <code>cur</code></p>""",
        "code_python": """class Solution:
    def countAndSay(self, n: int) -> str:
        if n == 1:
            return "1"
        cur = "1"
        for _ in range(n - 1):
            nxt = []
            i = 0
            while i < len(cur):
                ch = cur[i]
                j = i
                while j < len(cur) and cur[j] == ch:
                    j += 1
                nxt.append(str(j - i))
                nxt.append(ch)
                i = j
            cur = "".join(nxt)
        return cur""",
        "code_cpp": """class Solution {
public:
    string countAndSay(int n) {
        if (n == 1) return "1";
        string cur = "1";
        for (int round = 1; round < n; ++round) {
            string nxt;
            for (int i = 0; i < (int)cur.size(); ) {
                char ch = cur[i];
                int j = i;
                while (j < (int)cur.size() && cur[j] == ch) ++j;
                nxt += to_string(j - i);
                nxt += ch;
                i = j;
            }
            cur = move(nxt);
        }
        return cur;
    }
};
// 时间 O(L)，空间 O(L)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 计数与字符拼接顺序反了：应先写<strong>个数</strong>再写<strong>字符</strong>，<code>3</code> 个 <code>'2'</code> 是 <code>"32"</code> 而非 <code>"23"</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 循环次数 off-by-one：只需编码 <code>n-1</code> 次；多跑一轮会把答案再 RLE 一次，<code>n=4</code> 会错成 <code>"111221"</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 内层扫描未正确跳段：每处理完一段必须令 <code>i = j</code>，否则会在同一字符上死循环或重复计数。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：n = 1</div>
    <code>直接返回 "1"，不进入编码循环</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：n = 4</div>
    <code>经典手推链 "1"→"11"→"21"→"1211"</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：含多段相同模式</div>
    <code>"111221" 编码为 "312211"（3个1 + 2个2 + 1个1）</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：单字符段</div>
    <code>"21" 中两段长度均为 1 → "1211"</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：较大 n</div>
    <code>n = 30 时串长可达数千，仍须用 O(当前长度) 扫描，避免暴力递归重复计算</code>
</div>""",
    },

    "combinations": {
        "type": "回溯",
        "difficulty": "中等",
        "frontend_id": "77",
        "title": "组合",
        "time_complexity": "O(k · C(n,k))（共 C(n,k) 组组合，每组拷贝长度 k）",
        "space_complexity": "O(k)（递归栈深度，不计输出）",
        "description": """<p>给定两个整数 <code>n</code> 和 <code>k</code>，返回范围 <code>[1, n]</code> 中所有可能的 <code>k</code> 个数的<strong>组合</strong>。</p>
<p>你可以按 <strong>任意顺序</strong> 返回答案。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：n = 4, k = 2</div>
    <div class="example-output">输出：[[2,4],[3,4],[2,3],[1,2],[1,3],[1,4]]</div>
    <div class="example-explain">从 1～4 中选 2 个数，共 C(4,2)=6 种组合（顺序无关）。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：n = 1, k = 1</div>
    <div class="example-output">输出：[[1]]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>path</code></td><td>list&lt;int&gt;</td><td><b>定义</b>：当前已选数字组成的组合（升序片段）<br><b>维护</b>：DFS 每层在末尾追加一个比上一数更大的整数，回溯时 <code>pop</code> 撤销<br><b>更新</b>：尝试数字 <code>i</code> 时 <code>append(i)</code>；该分支探索完毕后 <code>pop</code></td></tr>
    <tr><td><code>start</code></td><td>int</td><td><b>定义</b>：本轮可选数字的下界（含自身），候选来自 <code>[start, n]</code><br><b>维护</b>：只从 <code>start</code> 往后选，保证组合内严格递增，避免 <code>[1,2]</code> 与 <code>[2,1]</code> 重复<br><b>更新</b>：选了 <code>i</code> 后下一层传 <code>start = i + 1</code></td></tr>
    <tr><td><code>need</code></td><td>int</td><td><b>定义</b>：距离凑满 <code>k</code> 个数还差几个（<code>k - len(path)</code>）<br><b>维护</b>：每追加一个数 <code>need</code> 减 1；为 0 时当前 <code>path</code> 即合法组合<br><b>更新</b>：循环上界剪枝：若从 <code>i</code> 到 <code>n</code> 剩余可选数不足 <code>need</code> 则 <code>break</code></td></tr>
    <tr><td><code>ans</code></td><td>list&lt;list&lt;int&gt;&gt;</td><td><b>定义</b>：所有长度为 <code>k</code> 的组合<br><b>维护</b>：仅当 <code>len(path) == k</code> 时将 <code>path</code> 的副本加入<br><b>更新</b>：每到达叶子层追加一次；中途不收集半成品</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：从 <code>1..n</code> 中任意选 <code>k</code> 个数的所有子集，检查大小是否为 <code>k</code>——思路对，但子集有 <code>2^n</code> 个，<code>n=20</code> 会爆。</p>
<p class="thinking-step">2. 重复在哪里？组合不关心顺序，<code>[1,2]</code> 与 <code>[2,1]</code> 是同一答案；若每层从 <code>1</code> 重新选，会大量生成排列等价物。</p>
<p class="thinking-step">3. 关键转化：维护 <code>start</code>，每层只从 <code>start..n</code> 选，且递归传 <code>i+1</code>，使 <code>path</code> 内数字严格递增，自然去重；<code>len(path)==k</code> 时收集。</p>
<p class="thinking-step">4. 剪枝：还需选 <code>need = k - len(path)</code> 个数时，若 <code>n - i + 1 &lt; need</code>，后面数字不够凑满，可直接 <code>break</code>。例 <code>n=4,k=2</code>：第一层 <code>i</code> 只需到 3，因为以 4 开头只剩一个数。</p>
<p class="thinking-step">5. 边界 <code>n=1,k=1</code> 直接 <code>[[1]]</code>；<code>n≤20</code>、答案规模可控，回溯 + 剪枝足够。</p>""",
        "code_steps": """<p class="code-step">1. 初始化结果 <code>ans</code> 与当前路径 <code>path</code></p>
<p class="code-step">2. 定义 DFS <code>backtrack(start)</code>：若 <code>len(path) == k</code>，将 <code>path[:]</code> 加入 <code>ans</code> 并返回</p>
<p class="code-step">3. 计算 <code>need = k - len(path)</code>，对 <code>i</code> 从 <code>start</code> 到 <code>n</code>：若 <code>n - i + 1 &lt; need</code> 则 <code>break</code>（剩余数字不够）</p>
<p class="code-step">4. 将 <code>i</code> 追加到 <code>path</code>，递归 <code>backtrack(i + 1)</code></p>
<p class="code-step">5. 回溯：从 <code>path</code> 弹出末尾元素，继续尝试下一个 <code>i</code></p>
<p class="code-step">6. 从 <code>backtrack(1)</code> 启动，返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def combine(self, n: int, k: int) -> list[list[int]]:
        ans: list[list[int]] = []
        path: list[int] = []

        def backtrack(start: int) -> None:
            if len(path) == k:
                ans.append(path[:])
                return
            need = k - len(path)
            for i in range(start, n + 1):
                if n - i + 1 < need:
                    break
                path.append(i)
                backtrack(i + 1)
                path.pop()

        backtrack(1)
        return ans""",
        "code_cpp": """class Solution {
public:
    vector<vector<int>> combine(int n, int k) {
        vector<vector<int>> ans;
        vector<int> path;

        function<void(int)> dfs = [&](int start) {
            if ((int)path.size() == k) {
                ans.push_back(path);
                return;
            }
            int need = k - (int)path.size();
            for (int i = start; i <= n; i++) {
                if (n - i + 1 < need) break;
                path.push_back(i);
                dfs(i + 1);
                path.pop_back();
            }
        };

        dfs(1);
        return ans;
    }
};
// 时间 O(k·C(n,k))，空间 O(k) 递归栈""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 把组合当排列：每层必须从 <code>start</code> 往后选并传 <code>i+1</code>，不能每层都从 <code>1</code> 枚举，否则会重复且漏剪枝意义。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 收集答案未拷贝 <code>path</code>：应 <code>ans.append(path[:])</code> 或在 C++ 于 <code>size==k</code> 时 push 当前 <code>path</code> 副本，否则回溯修改会污染结果。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记数量剪枝：不判断 <code>n - i + 1 &lt; need</code> 仍能通过，但在 <code>n</code> 较大时会多搜无效分支。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：k = n</div>
    <code>n = 4, k = 4 → [[1,2,3,4]]</code>（只能全选）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：k = 1</div>
    <code>n = 4, k = 1 → [[1],[2],[3],[4]]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：最小规模</div>
    <code>n = 1, k = 1 → [[1]]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：示例 1</div>
    <code>n = 4, k = 2 → 共 6 组，顺序任意</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：剪枝生效</div>
    <code>第一层在 n=4,k=2 时 i 最大为 3；以 4 开头无法凑满两个数</code>
</div>""",
    },

    "subsets": {
        "type": "回溯",
        "difficulty": "中等",
        "frontend_id": "78",
        "title": "子集",
        "time_complexity": "O(n · 2^n)（共 2^n 个子集，每个拷贝长度至多 n）",
        "space_complexity": "O(n)（递归栈深度与当前路径，不计输出）",
        "description": """<p>给你一个整数数组 <code>nums</code>，数组中的元素 <strong>互不相同</strong>。返回该数组所有可能的<strong>子集</strong>（幂集）。</p>
<p>解集 <strong>不能</strong> 包含重复的子集。你可以按 <strong>任意顺序</strong> 返回解集。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [1,2,3]</div>
    <div class="example-output">输出：[[],[1],[2],[1,2],[3],[1,3],[2,3],[1,2,3]]</div>
    <div class="example-explain">每个元素在子集中「选或不选」，共 2^3=8 种（含空集）。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [0]</div>
    <div class="example-output">输出：[[],[0]]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>path</code></td><td>list&lt;int&gt;</td><td><b>定义</b>：当前正在构造的子集（按原数组下标递增选取的元素）<br><b>维护</b>：DFS 在 <code>path</code> 末尾追加 <code>nums[i]</code>，回溯时 <code>pop</code> 撤销<br><b>更新</b>：进入一层递归前先记录当前 <code>path</code>；尝试分支时 <code>append</code>，返回后 <code>pop</code></td></tr>
    <tr><td><code>start</code></td><td>int</td><td><b>定义</b>：本轮可选元素在 <code>nums</code> 中的起始下标（含自身）<br><b>维护</b>：只从 <code>start</code> 往后选，保证子集内下标严格递增，避免同一集合因顺序不同重复出现<br><b>更新</b>：选了 <code>nums[i]</code> 后下一层传 <code>start = i + 1</code></td></tr>
    <tr><td><code>ans</code></td><td>list&lt;list&lt;int&gt;&gt;</td><td><b>定义</b>：幂集中全部子集<br><b>维护</b>：每次进入 DFS 时把当前 <code>path</code> 的副本加入（含空集对应的根调用）<br><b>更新</b>：不在叶子才收集——<strong>每一层</strong>都代表一个合法子集状态</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：用 0/1 掩码枚举 <code>2^n</code> 种选法，按位决定是否把 <code>nums[i]</code> 放进子集——思路正确，但实现上若按「排列式」逐位填集合，容易和「顺序不同、集合相同」搞混。</p>
<p class="thinking-step">2. 重复在哪里？子集只看「选了哪些数」，<code>{1,2}</code> 与 <code>{2,1}</code> 是同一子集；若每层从 0 重新枚举所有未选元素，会生成大量等价排列。</p>
<p class="thinking-step">3. 关键转化：与「组合」同款——维护 <code>start</code>，每层只考虑 <code>nums[start..]</code>，递归传 <code>i+1</code>，使选中元素对应下标单调递增，自然去重。</p>
<p class="thinking-step">4. 与组合题的差异：不必等 <code>path</code> 满长才收集；<strong>每进入一层 DFS，当前 path 就是一个合法子集</strong>（含空集）。例 <code>[1,2,3]</code>：先收 <code>[]</code>，再收 <code>[1]</code>、<code>[1,2]</code> 等。</p>
<p class="thinking-step">5. <code>n≤10</code>、元素互异，<code>2^n≤1024</code>，回溯足够；也可位运算迭代，但 DFS 更利于扩展到「子集 II」去重。</p>""",
        "code_steps": """<p class="code-step">1. 初始化结果 <code>ans</code> 与当前路径 <code>path</code></p>
<p class="code-step">2. 定义 DFS <code>backtrack(start)</code>：先将 <code>path[:]</code> 加入 <code>ans</code></p>
<p class="code-step">3. 对 <code>i</code> 从 <code>start</code> 到 <code>len(nums)-1</code>：将 <code>nums[i]</code> 追加到 <code>path</code></p>
<p class="code-step">4. 递归 <code>backtrack(i + 1)</code>，探索包含 <code>nums[i]</code> 的后续子集</p>
<p class="code-step">5. 回溯：从 <code>path</code> 弹出末尾，继续尝试更大的 <code>i</code></p>
<p class="code-step">6. 从 <code>backtrack(0)</code> 启动，返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def subsets(self, nums: list[int]) -> list[list[int]]:
        ans: list[list[int]] = []
        path: list[int] = []

        def backtrack(start: int) -> None:
            ans.append(path[:])
            for i in range(start, len(nums)):
                path.append(nums[i])
                backtrack(i + 1)
                path.pop()

        backtrack(0)
        return ans""",
        "code_cpp": """class Solution {
public:
    vector<vector<int>> subsets(vector<int>& nums) {
        vector<vector<int>> ans;
        vector<int> path;

        function<void(int)> dfs = [&](int start) {
            ans.push_back(path);
            for (int i = start; i < (int)nums.size(); i++) {
                path.push_back(nums[i]);
                dfs(i + 1);
                path.pop_back();
            }
        };

        dfs(0);
        return ans;
    }
};
// 时间 O(n·2^n)，空间 O(n) 递归栈""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 只在叶子收集：子集题应在<strong>每层 DFS 入口</strong>就把当前 <code>path</code> 记入答案，否则漏掉「不再往下选」的中间状态（如只选 <code>[1]</code> 不再选 2、3）。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 未用 <code>start</code> 去重：若 <code>i</code> 每层都从 0 枚举且用「visited」位，也能做对，但更易写错；标准写法是 <code>for (i = start; ...)</code> 且递归 <code>i+1</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 收集答案未拷贝 <code>path</code>：Python 应 <code>ans.append(path[:])</code>；C++ 在 push 时拷贝当前 <code>path</code> 向量，避免回溯污染已存结果。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单元素</div>
    <code>nums = [0] → [[],[0]]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：空集必含</div>
    <code>任意 nums → ans 中必有一项 []</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：示例 1 规模</div>
    <code>nums = [1,2,3] → 共 8 个子集</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：全选</div>
    <code>nums = [1,2] → 含 [1,2]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：互异保证</div>
    <code>本题无重复元素，无需排序去重；重复元素见「子集 II」</code>
</div>""",
    },

    "subsets-ii": {
        "type": "回溯",
        "difficulty": "中等",
        "frontend_id": "90",
        "title": "子集 II",
        "time_complexity": "O(n · 2^n)（最坏仍枚举全部不同子集；排序与同层去重减少重复输出）",
        "space_complexity": "O(n)（递归栈深度与当前路径，不计输出）",
        "description": """<p>给你一个整数数组 <code>nums</code>，其中可能包含重复元素，请你返回该数组所有可能的<strong>子集</strong>（幂集）。</p>
<p>解集 <strong>不能</strong> 包含重复的子集。返回的解集中，子集可以按 <strong>任意顺序</strong> 排列。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [1,2,2]</div>
    <div class="example-output">输出：[[],[1],[1,2],[1,2,2],[2],[2,2]]</div>
    <div class="example-explain">两个 2 来自不同下标，<code>[1,2]</code> 与 <code>[2,2]</code> 各出现一次；不会出现两个相同的 <code>[1,2]</code>。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [0]</div>
    <div class="example-output">输出：[[],[0]]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>path</code></td><td>list&lt;int&gt;</td><td><b>定义</b>：当前正在构造的子集（按排序后下标递增选取的元素）<br><b>维护</b>：DFS 在 <code>path</code> 末尾追加 <code>nums[i]</code>，回溯时 <code>pop</code> 撤销<br><b>更新</b>：进入一层递归前先记录当前 <code>path</code>；尝试分支时 <code>append</code>，返回后 <code>pop</code></td></tr>
    <tr><td><code>start</code></td><td>int</td><td><b>定义</b>：本轮可选元素在<strong>排序后</strong> <code>nums</code> 中的起始下标（含自身）<br><b>维护</b>：只从 <code>start</code> 往后选，保证子集内下标单调递增，避免排列等价重复<br><b>更新</b>：选了 <code>nums[i]</code> 后下一层传 <code>start = i + 1</code></td></tr>
    <tr><td><code>ans</code></td><td>list&lt;list&lt;int&gt;&gt;</td><td><b>定义</b>：幂集中全部<strong>互不相同</strong>的子集<br><b>维护</b>：每次进入 DFS 时把当前 <code>path</code> 的副本加入（与 #78 子集相同，每层都是合法状态）<br><b>更新</b>：配合排序 + 同层去重，保证不会向 <code>ans</code> 写入重复子集</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先照搬 #78「子集」：每层把当前 <code>path</code> 记入答案，用 <code>start</code> 只往后选——在 <code>[1,2,2]</code> 上会得到 <code>[1,2]</code> 两次（两个 2 各走一条分支），违反「解集不能重复」。</p>
<p class="thinking-step">2. 重复在哪里？一是排列等价（<code>{1,2}</code> 与 <code>{2,1}</code>），<code>start</code> 已解决；二是<strong>相同数值</strong>在同一层被多次当作「第一个新选元素」，生成相同子集（如两层都先选 2）。</p>
<p class="thinking-step">3. 关键转化：先对 <code>nums</code> 排序；回溯框架与 #78 相同，但在 <code>for i in range(start, n)</code> 里加同层去重——若 <code>i &gt; start</code> 且 <code>nums[i] == nums[i-1]</code> 则 <code>continue</code>（与 #40 组合总和 II 同款）。</p>
<p class="thinking-step">4. 例 <code>[1,2,2]</code> 排序不变：收 <code>[]</code> → 选 1 收 <code>[1]</code> → 再选第一个 2 收 <code>[1,2]</code>、<code>[1,2,2]</code>；同层第二个 2 作为「本层起点」被跳过，但可在更深层被选中，故仍有 <code>[2]</code>、<code>[2,2]</code>。</p>
<p class="thinking-step">5. <code>n≤10</code>，回溯足够；位运算枚举掩码也能做，但重复元素下掩码去重更绕，排序 + DFS 更直观。</p>""",
        "code_steps": """<p class="code-step">1. 对 <code>nums</code> 排序，初始化 <code>ans</code> 与 <code>path</code></p>
<p class="code-step">2. 定义 DFS <code>backtrack(start)</code>：先将 <code>path[:]</code> 加入 <code>ans</code></p>
<p class="code-step">3. 对 <code>i</code> 从 <code>start</code> 到 <code>len(nums)-1</code>：若 <code>i &gt; start</code> 且 <code>nums[i] == nums[i-1]</code>，<code>continue</code>（同层去重）</p>
<p class="code-step">4. 将 <code>nums[i]</code> 追加到 <code>path</code>，递归 <code>backtrack(i + 1)</code></p>
<p class="code-step">5. 回溯：从 <code>path</code> 弹出末尾，继续尝试更大的 <code>i</code></p>
<p class="code-step">6. 从 <code>backtrack(0)</code> 启动，返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def subsetsWithDup(self, nums: list[int]) -> list[list[int]]:
        nums.sort()
        ans: list[list[int]] = []
        path: list[int] = []

        def backtrack(start: int) -> None:
            ans.append(path[:])
            for i in range(start, len(nums)):
                if i > start and nums[i] == nums[i - 1]:
                    continue
                path.append(nums[i])
                backtrack(i + 1)
                path.pop()

        backtrack(0)
        return ans""",
        "code_cpp": """class Solution {
public:
    vector<vector<int>> subsetsWithDup(vector<int>& nums) {
        sort(nums.begin(), nums.end());
        vector<vector<int>> ans;
        vector<int> path;

        function<void(int)> dfs = [&](int start) {
            ans.push_back(path);
            for (int i = start; i < (int)nums.size(); i++) {
                if (i > start && nums[i] == nums[i - 1]) continue;
                path.push_back(nums[i]);
                dfs(i + 1);
                path.pop_back();
            }
        };

        dfs(0);
        return ans;
    }
};
// 时间 O(n·2^n)，空间 O(n) 递归栈""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 未排序就同层去重：<code>nums[i]==nums[i-1]</code> 只在<strong>相邻相等</strong>时有效，必须先 <code>sort</code>，否则重复值分散在不同位置无法跳过。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 去重条件写成 <code>i &gt; 0</code>：会误杀「不同层各选一个相同值」的合法子集（如 <code>[1,1]</code>）；必须是 <code>i &gt; start</code>，只跳过<strong>同一层</strong>的重复起点。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 只在叶子收集：与 #78 相同，应在<strong>每层 DFS 入口</strong>记录 <code>path</code>，否则漏掉「不再往下选」的中间子集（如只含一个 2 的 <code>[2]</code>）。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：全相同</div>
    <code>nums = [2,2,2] → [[],[2],[2,2],[2,2,2]] 共 4 项</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：示例 1</div>
    <code>nums = [1,2,2] → 6 个子集，无重复</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：单元素</div>
    <code>nums = [0] → [[],[0]]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：空集必含</div>
    <code>任意 nums → ans 第一项为 []</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：负数与排序</div>
    <code>nums = [-1,0,1] → 排序后回溯，子集个数仍为 2^n</code>
</div>""",
    },

    "word-search": {
        "type": "回溯",
        "difficulty": "中等",
        "frontend_id": "79",
        "title": "单词搜索",
        "time_complexity": "O(m·n·3^L)（L 为 word 长度；首步四向、之后每步至多 3 向，m·n 为起点枚举）",
        "space_complexity": "O(L)（递归栈深度，不计原地改格子的临时标记）",
        "description": """<p>给定一个 <code>m x n</code> 二维字符网格 <code>board</code> 和一个字符串单词 <code>word</code>。如果 <code>word</code> 存在于网格中，返回 <code>true</code>；否则，返回 <code>false</code>。</p>
<p>单词必须按照字母顺序，通过<strong>水平或垂直相邻</strong>的单元格内的字母构成。同一个单元格内的字母<strong>不允许被重复使用</strong>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：board = [["A","B","C","E"],["S","F","C","S"],["A","D","E","E"]], word = "ABCCED"</div>
    <div class="example-output">输出：true</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：board = [["A","B","C","E"],["S","F","C","S"],["A","D","E","E"]], word = "SEE"</div>
    <div class="example-output">输出：true</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：board = [["A","B","C","E"],["S","F","C","S"],["A","D","E","E"]], word = "ABCB"</div>
    <div class="example-output">输出：false</div>
    <div class="example-explain">路径不能走回头路重复使用同一格子的 'B'。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>r, c</code></td><td>int</td><td><b>定义</b>：当前正在匹配的格子坐标<br><b>维护</b>：DFS 每步只向四邻之一移动一格，且不出界<br><b>更新</b>：从起点 <code>(r,c)</code> 出发，递归时传入邻居坐标</td></tr>
    <tr><td><code>k</code></td><td>int</td><td><b>定义</b>：下一步要匹配的字符在 <code>word</code> 中的下标（当前已匹配 <code>word[0..k-1]</code>）<br><b>维护</b>：进入格子前要求 <code>board[r][c] == word[k]</code>；匹配成功后下一层传 <code>k+1</code><br><b>更新</b>：<code>k == len(word)</code> 时整条路径匹配完成，返回成功</td></tr>
    <tr><td><code>board[r][c]</code></td><td>char</td><td><b>定义</b>：网格字母；同时承担「是否已在本路径中使用」的标记<br><b>维护</b>：进入 DFS 时暂改为占位符（如 <code>'#'</code>），回溯时恢复原字符，避免同一路径重复踩格<br><b>更新</b>：成功探索后必须还原，否则兄弟分支无法复用该格</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力直觉：从每个格子当起点，用 DFS 尝试拼出 <code>word</code> 的每个字母——方向只有上下左右，路径长度最多 <code>L = len(word) ≤ 15</code>，网格也仅 <code>6×6</code>，回溯可行。</p>
<p class="thinking-step">2. 重复在哪里？同一条搜索路径不能两次经过同一格子；若只记坐标集合而不「撤销」，回溯到上一层时仍会误以为该格已用，漏掉其他合法路径。</p>
<p class="thinking-step">3. 关键转化：把「已访问」绑在格子上——匹配 <code>word[k]</code> 时暂时把 <code>board[r][c]</code> 改成 <code>'#'</code>，返回前改回去；这样同一 DFS 栈内自然满足「不重复使用格子」。</p>
<p class="thinking-step">4. 外层枚举：凡 <code>board[r][c] == word[0]</code> 的格子都可能是起点，任一 <code>dfs(r,c,0)</code> 为真即答案为真。</p>
<p class="thinking-step">5. 剪枝：字符不等直接返回；<code>L</code> 很小，不必再建额外 <code>visited</code> 数组，原地标记最省空间。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>word</code> 为空，按题意可视为 <code>true</code>（一般 <code>len(word) ≥ 1</code>）</p>
<p class="code-step">2. 双重循环找所有 <code>board[r][c] == word[0]</code> 的起点，调用 <code>dfs(r, c, 0)</code></p>
<p class="code-step">3. <code>dfs(r, c, k)</code>：越界、格子为 <code>'#'</code>、或 <code>board[r][c] != word[k]</code> 则失败</p>
<p class="code-step">4. 若 <code>k == len(word) - 1</code>，当前格是最后一个字母，返回 <code>true</code></p>
<p class="code-step">5. 保存 <code>ch = board[r][c]</code>，置 <code>board[r][c] = '#'</code>，四方向递归 <code>dfs(..., k+1)</code></p>
<p class="code-step">6. 任一方向成功则返回 <code>true</code>；否则恢复 <code>board[r][c] = ch</code> 并返回 <code>false</code></p>""",
        "code_python": """class Solution:
    def exist(self, board: list[list[str]], word: str) -> bool:
        m, n = len(board), len(board[0])

        def dfs(r: int, c: int, k: int) -> bool:
            if board[r][c] != word[k]:
                return False
            if k == len(word) - 1:
                return True
            ch = board[r][c]
            board[r][c] = "#"
            for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < m and 0 <= nc < n and dfs(nr, nc, k + 1):
                    board[r][c] = ch
                    return True
            board[r][c] = ch
            return False

        for r in range(m):
            for c in range(n):
                if board[r][c] == word[0] and dfs(r, c, 0):
                    return True
        return False""",
        "code_cpp": """class Solution {
    int m, n;

    bool dfs(vector<vector<char>>& board, int r, int c, const string& word, int k) {
        if (board[r][c] != word[k])
            return false;
        if (k == (int)word.size() - 1)
            return true;
        char ch = board[r][c];
        board[r][c] = '#';
        const int dr[4] = {0, 0, 1, -1};
        const int dc[4] = {1, -1, 0, 0};
        for (int t = 0; t < 4; t++) {
            int nr = r + dr[t], nc = c + dc[t];
            if (nr >= 0 && nr < m && nc >= 0 && nc < n && dfs(board, nr, nc, word, k + 1)) {
                board[r][c] = ch;
                return true;
            }
        }
        board[r][c] = ch;
        return false;
    }

public:
    bool exist(vector<vector<char>>& board, string word) {
        m = board.size();
        n = board[0].size();
        for (int r = 0; r < m; r++) {
            for (int c = 0; c < n; c++) {
                if (board[r][c] == word[0] && dfs(board, r, c, word, 0))
                    return true;
            }
        }
        return false;
    }
};
// 时间 O(m·n·3^L)，空间 O(L) 递归栈""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 回溯未恢复格子：忘记把 <code>'#'</code> 改回原字符，会导致其他起点或分支误判「该格已用」。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 终点判断：应在匹配当前格为 <code>word[k]</code> 后，若 <code>k == len(word)-1</code> 直接成功，避免无意义地向四邻继续搜。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 用全局 <code>visited</code> 却不按层回溯：应随 DFS 撤销标记；更简洁的做法是原地改 <code>board</code>，与岛屿 DFS 类似。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单格单词</div>
    <code>board = [["A"]], word = "A" → true</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：首字母不存在</div>
    <code>board 中无 word[0] → false</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：示例 3 回头路</div>
    <code>word = "ABCB" → false（不能重复用同一 B）</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：共享前缀多起点</div>
    <code>多个 'S' 作起点时，应分别 DFS，任一成功即可</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：最短失败</div>
    <code>board = [["A"]], word = "B" → false</code>
</div>""",
    },

    "combination-sum": {
        "type": "回溯",
        "difficulty": "中等",
        "frontend_id": "39",
        "title": "组合总和",
        "time_complexity": "O(N^(T/min))（N 为候选数，T 为 target，min 为最小候选值；剪枝后远好于全枚举）",
        "space_complexity": "O(T/min)（递归栈深度，不计输出）",
        "description": """<p>给你一个 <strong>无重复元素</strong> 的整数数组 <code>candidates</code> 和一个目标整数 <code>target</code>，找出 <code>candidates</code> 中可以使数字和为目标数 <code>target</code> 的所有<strong>不同组合</strong>，并以列表形式返回。你可以按<strong>任意顺序</strong> 返回这些组合。</p>
<p><code>candidates</code> 中的<strong>同一个</strong> 数字可以<strong>无限制重复被选取</strong>。如果至少一个数字的被选数量不同，则两种组合是不同的。</p>
<p>对于给定的输入，保证和为 <code>target</code> 的不同组合数少于 <code>150</code> 个。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：candidates = [2,3,6,7], target = 7</div>
    <div class="example-output">输出：[[2,2,3],[7]]</div>
    <div class="example-explain">2 和 3 可以形成一组候选，2 + 2 + 3 = 7。注意 2 可以使用多次。7 也是一个候选，7 = 7。仅有这两种组合。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：candidates = [2,3,5], target = 8</div>
    <div class="example-output">输出：[[2,2,2,2],[2,3,3],[3,5]]</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：candidates = [2], target = 1</div>
    <div class="example-output">输出：[]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>path</code></td><td>list&lt;int&gt;</td><td><b>定义</b>：当前正在构造的组合（已选数字序列）<br><b>维护</b>：DFS 每层在末尾追加一个候选数，回溯时 <code>pop</code> 撤销<br><b>更新</b>：尝试 <code>candidates[i]</code> 时 <code>append</code>；该分支探索完毕后 <code>pop</code></td></tr>
    <tr><td><code>remain</code></td><td>int</td><td><b>定义</b>：距离 <code>target</code> 还差多少和<br><b>维护</b>：每选一个数 <code>x</code>，子问题变为 <code>remain - x</code><br><b>更新</b>：<code>remain == 0</code> 时收集答案；<code>remain &lt; 0</code> 时剪枝返回</td></tr>
    <tr><td><code>start</code></td><td>int</td><td><b>定义</b>：本轮可选候选的起始下标（含自身）<br><b>维护</b>：只从 <code>candidates[start..]</code> 中选，保证组合不重复（如不会出现 <code>[3,2,2]</code> 与 <code>[2,2,3]</code>）<br><b>更新</b>：选 <code>candidates[i]</code> 后递归传 <code>i</code>（非 <code>i+1</code>），允许同一数重复使用</td></tr>
    <tr><td><code>ans</code></td><td>list&lt;list&lt;int&gt;&gt;</td><td><b>定义</b>：所有和为 <code>target</code> 的不同组合<br><b>维护</b>：仅当 <code>remain == 0</code> 时将 <code>path</code> 的副本加入<br><b>更新</b>：每到达合法叶子追加一次；中途不收集半成品</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：从 <code>candidates</code> 中任意选若干个（可重复），枚举所有子序列，检查总和是否等于 <code>target</code>——思路对，但组合爆炸，且 <code>[2,3]</code> 与 <code>[3,2]</code> 会被当成两种答案。</p>
<p class="thinking-step">2. 重复在哪里？每多选一个数，子问题变成「在<strong>剩余目标和</strong>下继续选数」；很多分支在 <code>remain</code> 变负后仍会继续深搜，白白浪费。</p>
<p class="thinking-step">3. 关键转化：用 <code>start</code> 控制「只从当前下标往后选」，既避免 <code>[2,3]</code>/<code>[3,2]</code> 重复，又允许同一数重复用（递归传 <code>i</code> 而非 <code>i+1</code>）；<code>remain == 0</code> 收集，<code>remain &lt; 0</code> 剪枝。</p>
<p class="thinking-step">4. 例 1 <code>candidates=[2,3,6,7], target=7</code>：先试 <code>2</code>（remain=5）再试 <code>2</code>（remain=3）再试 <code>3</code>（remain=0）→ 得到 <code>[2,2,3]</code>；另一路直接选 <code>7</code> → <code>[7]</code>。</p>
<p class="thinking-step">5. 可先对 <code>candidates</code> 排序，遇到 <code>candidates[i] &gt; remain</code> 时后面更大可提前 <code>break</code>；题目保证答案 &lt; 150 组，剪枝后可行。</p>""",
        "code_steps": """<p class="code-step">1. 初始化结果 <code>ans</code>，可选对 <code>candidates</code> 排序以便剪枝</p>
<p class="code-step">2. 定义 DFS <code>backtrack(start, remain, path)</code>：若 <code>remain == 0</code>，将 <code>path[:]</code> 加入 <code>ans</code> 并返回；若 <code>remain &lt; 0</code> 则剪枝返回</p>
<p class="code-step">3. 对 <code>i</code> 从 <code>start</code> 到 <code>len(candidates)-1</code>：若 <code>candidates[i] &gt; remain</code> 可 <code>break</code>（已排序时）</p>
<p class="code-step">4. 将 <code>candidates[i]</code> 追加到 <code>path</code>，递归 <code>backtrack(i, remain - candidates[i], path)</code>（传 <code>i</code> 允许重复选）</p>
<p class="code-step">5. 回溯：从 <code>path</code> 弹出末尾元素，继续尝试下一个 <code>i</code></p>
<p class="code-step">6. 从 <code>backtrack(0, target, [])</code> 启动，返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def combinationSum(self, candidates: list[int], target: int) -> list[list[int]]:
        ans: list[list[int]] = []
        candidates.sort()

        def backtrack(start: int, remain: int, path: list[int]) -> None:
            if remain == 0:
                ans.append(path[:])
                return
            if remain < 0:
                return
            for i in range(start, len(candidates)):
                if candidates[i] > remain:
                    break
                path.append(candidates[i])
                backtrack(i, remain - candidates[i], path)
                path.pop()

        backtrack(0, target, [])
        return ans""",
        "code_cpp": """class Solution {
public:
    vector<vector<int>> combinationSum(vector<int>& candidates, int target) {
        vector<vector<int>> ans;
        vector<int> path;
        sort(candidates.begin(), candidates.end());

        function<void(int, int)> dfs = [&](int start, int remain) {
            if (remain == 0) {
                ans.push_back(path);
                return;
            }
            if (remain < 0) return;
            for (int i = start; i < (int)candidates.size(); i++) {
                if (candidates[i] > remain) break;
                path.push_back(candidates[i]);
                dfs(i, remain - candidates[i]);
                path.pop_back();
            }
        };

        dfs(0, target);
        return ans;
    }
};
// 时间 O(N^(T/min))，空间 O(T/min) 递归栈""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 递归下标传 <code>i+1</code>：本题允许同一数重复使用，必须传 <code>i</code>；传 <code>i+1</code> 会漏解（如 <code>[2,2,3]</code>）。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 组合去重失败：若每层从 <code>0</code> 开始选会产生 <code>[2,3]</code> 与 <code>[3,2]</code> 重复，必须用 <code>start</code> 限制只往后选。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 收集答案时未拷贝 <code>path</code>：应 <code>ans.append(path[:])</code> 或 C++ 中在 <code>remain==0</code> 时 push 当前 <code>path</code> 副本，否则后续修改会污染已收集结果。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：无解</div>
    <code>candidates = [2], target = 1 → []</code>（最小候选 2 已大于 target）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单元素凑满</div>
    <code>candidates = [7], target = 7 → [[7]]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：同一数多次使用</div>
    <code>candidates = [2,3,5], target = 8 → 含 [2,2,2,2]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：示例 1</div>
    <code>[2,3,6,7], target=7 → [[2,2,3],[7]]</code>，恰好两组
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：候选无序输入</div>
    <code>排序不影响正确性，但有助于 remain 剪枝</code>
</div>""",
    },
    "combination-sum-ii": {
        "type": "回溯",
        "difficulty": "中等",
        "frontend_id": "40",
        "title": "组合总和 II",
        "time_complexity": "O(2^N)（N 为候选数；排序 + 剪枝 + 同层去重后远好于全子集枚举）",
        "space_complexity": "O(N)（递归栈深度，不计输出）",
        "description": """<p>给定一个候选人编号的集合 <code>candidates</code> 和一个目标数 <code>target</code>，找出 <code>candidates</code> 中所有可以使数字和为 <code>target</code> 的组合。</p>
<p><code>candidates</code> 中的每个数字在每个组合中只能使用 <strong>一次</strong>。</p>
<p><strong>注意：</strong>解集不能包含重复的组合。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：candidates = [10,1,2,7,6,1,5], target = 8</div>
    <div class="example-output">输出：[[1,1,6],[1,2,5],[1,7],[2,6]]</div>
    <div class="example-explain">1 和 1 来自两个不同的 1，可以一起使用；1,2,5 与 2,5,1 视为同一组合，只保留一种。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：candidates = [2,5,2,1,2], target = 5</div>
    <div class="example-output">输出：[[1,2,2],[5]]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>path</code></td><td>list&lt;int&gt;</td><td><b>定义</b>：当前正在构造的组合（已选数字序列）<br><b>维护</b>：DFS 每层在末尾追加一个候选数，回溯时 <code>pop</code> 撤销<br><b>更新</b>：尝试 <code>candidates[i]</code> 时 <code>append</code>；该分支探索完毕后 <code>pop</code></td></tr>
    <tr><td><code>remain</code></td><td>int</td><td><b>定义</b>：距离 <code>target</code> 还差多少和<br><b>维护</b>：每选一个数 <code>x</code>，子问题变为 <code>remain - x</code><br><b>更新</b>：<code>remain == 0</code> 时收集答案；<code>remain &lt; 0</code> 时剪枝返回</td></tr>
    <tr><td><code>start</code></td><td>int</td><td><b>定义</b>：本轮可选候选的起始下标（含自身）<br><b>维护</b>：只从 <code>candidates[start..]</code> 中选，保证组合不重复（如不会出现 <code>[1,2,5]</code> 与 <code>[2,5,1]</code>）<br><b>更新</b>：选 <code>candidates[i]</code> 后递归传 <code>i+1</code>（每个数最多用一次）</td></tr>
    <tr><td><code>ans</code></td><td>list&lt;list&lt;int&gt;&gt;</td><td><b>定义</b>：所有和为 <code>target</code> 的不同组合<br><b>维护</b>：仅当 <code>remain == 0</code> 时将 <code>path</code> 的副本加入<br><b>更新</b>：每到达合法叶子追加一次；中途不收集半成品</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：从 <code>candidates</code> 中任选若干个（每个最多一次），枚举所有子集，检查总和是否等于 <code>target</code>——思路对，但组合爆炸，且输入有重复数字时会产生重复答案（如两个 1 分别选会生成相同组合）。</p>
<p class="thinking-step">2. 重复在哪里？一是排列等价（<code>[1,2,5]</code> 与 <code>[2,5,1]</code>），用 <code>start</code> 只往后选可解决；二是相同数值的候选（如两个 1）在同一层被多次尝试，会生成重复组合。</p>
<p class="thinking-step">3. 关键转化：先对 <code>candidates</code> 排序；每层从 <code>start</code> 往后选，递归传 <code>i+1</code>（不可重复选）；同层去重：若 <code>i &gt; start</code> 且 <code>candidates[i] == candidates[i-1]</code> 则 <code>continue</code>，跳过等价分支。</p>
<p class="thinking-step">4. 例 1 排序后 <code>[1,1,2,5,6,7,10], target=8</code>：第一层选第一个 1（remain=7）→ 再选第二个 1（remain=6）→ 选 6（remain=0）→ <code>[1,1,6]</code>；另一路选 1+2+5 等。</p>
<p class="thinking-step">5. 与 #39 组合总和的区别：本题每个数只能用一次（传 <code>i+1</code>），且必须排序 + 同层去重；<code>remain &lt; 0</code> 或 <code>candidates[i] &gt; remain</code> 时剪枝。</p>""",
        "code_steps": """<p class="code-step">1. 对 <code>candidates</code> 排序，初始化结果 <code>ans</code></p>
<p class="code-step">2. 定义 DFS <code>backtrack(start, remain, path)</code>：若 <code>remain == 0</code>，将 <code>path[:]</code> 加入 <code>ans</code> 并返回；若 <code>remain &lt; 0</code> 则剪枝返回</p>
<p class="code-step">3. 对 <code>i</code> 从 <code>start</code> 到 <code>len(candidates)-1</code>：若 <code>candidates[i] &gt; remain</code> 可 <code>break</code>；若 <code>i &gt; start</code> 且 <code>candidates[i] == candidates[i-1]</code> 则 <code>continue</code>（同层去重）</p>
<p class="code-step">4. 将 <code>candidates[i]</code> 追加到 <code>path</code>，递归 <code>backtrack(i+1, remain - candidates[i], path)</code>（传 <code>i+1</code> 保证每个数最多用一次）</p>
<p class="code-step">5. 回溯：从 <code>path</code> 弹出末尾元素，继续尝试下一个 <code>i</code></p>
<p class="code-step">6. 从 <code>backtrack(0, target, [])</code> 启动，返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def combinationSum2(self, candidates: list[int], target: int) -> list[list[int]]:
        ans: list[list[int]] = []
        candidates.sort()

        def backtrack(start: int, remain: int, path: list[int]) -> None:
            if remain == 0:
                ans.append(path[:])
                return
            if remain < 0:
                return
            for i in range(start, len(candidates)):
                if candidates[i] > remain:
                    break
                if i > start and candidates[i] == candidates[i - 1]:
                    continue
                path.append(candidates[i])
                backtrack(i + 1, remain - candidates[i], path)
                path.pop()

        backtrack(0, target, [])
        return ans""",
        "code_cpp": """class Solution {
public:
    vector<vector<int>> combinationSum2(vector<int>& candidates, int target) {
        vector<vector<int>> ans;
        vector<int> path;
        sort(candidates.begin(), candidates.end());

        function<void(int, int)> dfs = [&](int start, int remain) {
            if (remain == 0) {
                ans.push_back(path);
                return;
            }
            if (remain < 0) return;
            for (int i = start; i < (int)candidates.size(); i++) {
                if (candidates[i] > remain) break;
                if (i > start && candidates[i] == candidates[i - 1]) continue;
                path.push_back(candidates[i]);
                dfs(i + 1, remain - candidates[i]);
                path.pop_back();
            }
        };

        dfs(0, target);
        return ans;
    }
};
// 时间 O(2^N)，空间 O(N) 递归栈""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 递归下标传 <code>i</code> 而非 <code>i+1</code>：本题每个数只能用一次，传 <code>i</code> 会重复选同一位置，产生非法组合。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记同层去重：输入 <code>[1,1,2]</code> 时，若不跳过 <code>candidates[i]==candidates[i-1]</code>（当 <code>i&gt;start</code>），会输出两个 <code>[1,2]</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 去重条件写错：应写 <code>i &gt; start</code> 时跳过，而非 <code>i &gt; 0</code>；后者会误杀跨层合法分支（如两个 1 分属不同层时都需要）。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：无解</div>
    <code>candidates = [3,4], target = 2 → []</code>（最小候选已大于 target）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单元素凑满</div>
    <code>candidates = [5,2,2,1,2], target = 5 → 含 [5]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：重复数字</div>
    <code>candidates = [10,1,2,7,6,1,5], target = 8 → 含 [1,1,6]</code>（两个 1 来自不同位置，合法）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：示例 2</div>
    <code>[2,5,2,1,2], target=5 → [[1,2,2],[5]]</code>，排序去重后恰好两组
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：target 等于某候选</div>
    <code>candidates = [1,1], target = 1 → [[1]]</code>（只选其中一个 1，同层去重保证不重复）
</div>""",
    },
    "first-missing-positive": {
        "type": "数组原地哈希",
        "difficulty": "困难",
        "frontend_id": "41",
        "title": "缺失的第一个正数",
        "time_complexity": "O(N)（每个元素最多被交换到正确位置一次）",
        "space_complexity": "O(1)（只用常数额外变量，原地修改数组）",
        "description": """<p>给你一个未排序的整数数组 <code>nums</code>，请你找出其中没有出现的最小的正整数。</p>
<p>请你实现时间复杂度为 <code>O(n)</code> 并且只使用常数级别额外空间的解决方案。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [1,2,0]</div>
    <div class="example-output">输出：3</div>
    <div class="example-explain">范围 [1,2] 中的数字都在数组中。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [3,4,-1,1]</div>
    <div class="example-output">输出：2</div>
    <div class="example-explain">1 在数组中，但 2 没有。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：nums = [7,8,9,11,12]</div>
    <div class="example-output">输出：1</div>
    <div class="example-explain">最小的正数 1 没有出现。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>n</code></td><td>int</td><td><b>定义</b>：数组长度，答案只可能落在 <code>[1, n+1]</code><br><b>维护</b>：有效正整数 <code>x</code> 若存在，必在 <code>1..n</code> 内（大于 <code>n</code> 的数不可能是最小缺失正数）<br><b>更新</b>：初始化后不变，用于界定「该放哪里」与最终扫描上界</td></tr>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：当前正在整理的数组下标<br><b>维护</b>：从左到右扫，保证 <code>nums[0..i-1]</code> 已就位（<code>nums[j]==j+1</code>）<br><b>更新</b>：当前位置元素归位或判定为垃圾后 <code>i++</code></td></tr>
    <tr><td><code>nums[k]</code></td><td>int</td><td><b>定义</b>：下标 <code>k</code> 处的值；语义上应存放整数 <code>k+1</code>（若该数存在于原数组）<br><b>维护</b>：把每个合法值 <code>x∈[1,n]</code> 交换到 <code>nums[x-1]</code>，形成「值 <code>x</code> 住在下标 <code>x-1</code>」的原地哈希表<br><b>更新</b>：通过 <code>swap(nums[i], nums[nums[i]-1])</code> 循环搬运，直到 <code>nums[i]</code> 不在 <code>[1,n]</code> 或已在正确位置</td></tr>
    <tr><td><code>ans</code></td><td>int</td><td><b>定义</b>：第一个缺失的正整数<br><b>维护</b>：第二遍扫描找最小 <code>i</code> 使 <code>nums[i] != i+1</code>，则 <code>ans = i+1</code><br><b>更新</b>：若 <code>1..n</code> 全在位，<code>ans = n+1</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：用哈希集合记录 <code>nums</code> 里所有正数，再从 <code>1</code> 开始递增找第一个不在集合里的——正确，但需要 <code>O(n)</code> 额外空间，不满足题意。</p>
<p class="thinking-step">2. 重复在哪里？我们其实只关心 <code>1..n</code> 哪些出现了；大于 <code>n</code> 的数和 ≤0 的数都是噪声，可以忽略。</p>
<p class="thinking-step">3. 关键转化：把数组当成长度为 <code>n</code> 的哈希桶——值 <code>x</code>（<code>1≤x≤n</code>）应该放在下标 <code>x-1</code>。对每个位置 <code>i</code>，若 <code>nums[i]</code> 是合法值且还没在正确位置，就与 <code>nums[nums[i]-1]</code> 交换，直到当前位无法继续换。</p>
<p class="thinking-step">4. 例 2 <code>[3,4,-1,1]</code>：<code>i=0</code> 把 3 换到 index 2 → <code>[−1,4,3,1]</code>；<code>i=1</code> 把 4 换到 index 3 → <code>[−1,1,3,4]</code>；<code>i=1</code> 再把 1 换到 index 0 → <code>[1,−1,3,4]</code>。第二遍扫描：<code>nums[1]=−1≠2</code>，答案 2。</p>
<p class="thinking-step">5. 为什么 <code>while</code> 不会死循环？每次交换都让某个合法值到达最终位置，每个下标最多被「填对」一次，总交换次数 <code>O(n)</code>。</p>""",
        "code_steps": """<p class="code-step">1. 令 <code>n = len(nums)</code>，第一遍原地整理：对 <code>i</code> 从 <code>0</code> 到 <code>n-1</code></p>
<p class="code-step">2. 当 <code>1 ≤ nums[i] ≤ n</code> 且 <code>nums[i] ≠ nums[nums[i]-1]</code> 时，交换 <code>nums[i]</code> 与 <code>nums[nums[i]-1]</code>（把 <code>nums[i]</code> 送到它应在的下标）</p>
<p class="code-step">3. 内层 <code>while</code> 结束说明当前位已是垃圾值（≤0 或 &gt;n）或已就位，<code>i++</code> 处理下一位</p>
<p class="code-step">4. 第二遍扫描：找最小 <code>i</code> 使 <code>nums[i] ≠ i+1</code>，返回 <code>i+1</code></p>
<p class="code-step">5. 若 <code>1..n</code> 全部在位，返回 <code>n+1</code></p>""",
        "code_python": """class Solution:
    def firstMissingPositive(self, nums: list[int]) -> int:
        n = len(nums)
        for i in range(n):
            while 1 <= nums[i] <= n and nums[i] != nums[nums[i] - 1]:
                j = nums[i] - 1
                nums[i], nums[j] = nums[j], nums[i]
        for i in range(n):
            if nums[i] != i + 1:
                return i + 1
        return n + 1""",
        "code_cpp": """class Solution {
public:
    int firstMissingPositive(vector<int>& nums) {
        int n = nums.size();
        for (int i = 0; i < n; i++) {
            while (nums[i] >= 1 && nums[i] <= n && nums[i] != nums[nums[i] - 1]) {
                int j = nums[i] - 1;
                swap(nums[i], nums[j]);
            }
        }
        for (int i = 0; i < n; i++) {
            if (nums[i] != i + 1) return i + 1;
        }
        return n + 1;
    }
};
// 时间 O(N)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 用 <code>if</code> 只交换一次：例如 <code>[3,4,-1,1]</code> 在 <code>i=0</code> 换完后当前位仍是 3 的「错值」，必须用 <code>while</code> 持续交换直到无法继续。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记判重 <code>nums[i] != nums[nums[i]-1]</code>：若目标位已是相同值（重复数字），再交换会死循环。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 第二遍扫描条件写错：应比较 <code>nums[i] != i+1</code>，不是 <code>nums[i] != i</code>；下标从 0 开始，期望存放的是 <code>i+1</code>。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：全为负数</div>
    <code>nums = [-1,-2,-3] → 1</code>（没有任何正数，最小缺失正数为 1）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：已连续 1..n</div>
    <code>nums = [1,2,3] → 4</code>（1..n 都在，答案为 n+1）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：含重复与垃圾值</div>
    <code>nums = [3,4,-1,1] → 2</code>（-1 与重复值被留在错误位置，不影响扫描）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：全大于 n</div>
    <code>nums = [7,8,9,11,12] → 1</code>（没有任何 1..n 的有效值）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：单元素</div>
    <code>nums = [1] → 2</code>；<code>nums = [2] → 1</code>
</div>""",
    },
    "multiply-strings": {
        "type": "数学模拟",
        "difficulty": "中等",
        "frontend_id": "43",
        "title": "字符串相乘",
        "time_complexity": "O(m × n)（m、n 为两串长度，每位与每位相乘一次）",
        "space_complexity": "O(m + n)（结果数组长度最多 m+n 位）",
        "description": """<p>给定两个以字符串形式表示的非负整数 <code>num1</code> 和 <code>num2</code>，返回 <code>num1</code> 和 <code>num2</code> 的乘积，它们的乘积也表示为字符串形式。</p>
<p><strong>注意：</strong>不能使用任何内置的 BigInteger 库或直接将输入转换为整数。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：num1 = "2", num2 = "3"</div>
    <div class="example-output">输出："6"</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：num1 = "123", num2 = "456"</div>
    <div class="example-output">输出："56088"</div>
    <div class="example-explain">123 × 456 = 56088，模拟竖式乘法：每位相乘后按位累加进位。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>m, n</code></td><td>int</td><td><b>定义</b>：<code>num1</code>、<code>num2</code> 的长度<br><b>维护</b>：乘积最多 <code>m+n</code> 位，结果数组长度由此确定<br><b>更新</b>：初始化后不变</td></tr>
    <tr><td><code>res</code></td><td>int[]</td><td><b>定义</b>：长度为 <code>m+n</code> 的数位数组，<code>res[k]</code> 表示乘积从右数第 <code>k</code> 位的数字（低位在右）<br><b>维护</b>：模拟竖式乘法，<code>num1[i]×num2[j]</code> 的贡献落在 <code>res[i+j]</code> 与 <code>res[i+j+1]</code><br><b>更新</b>：每对数位相乘后 <code>res[p2] += mul</code>，再向 <code>res[p1]</code> 传递进位</td></tr>
    <tr><td><code>i, j</code></td><td>int</td><td><b>定义</b>：<code>num1</code>、<code>num2</code> 当前参与相乘的字符下标（从右向左）<br><b>维护</b>：双重循环枚举所有数位对，覆盖竖式中每一次「个位×个位、个位×十位…」<br><b>更新</b>：<code>i</code> 从 <code>m-1</code> 到 <code>0</code>，内层 <code>j</code> 从 <code>n-1</code> 到 <code>0</code></td></tr>
    <tr><td><code>mul</code></td><td>int</td><td><b>定义</b>：当前两位数字的乘积 <code>int(num1[i]) × int(num2[j])</code><br><b>维护</b>：范围 <code>0..81</code>，加上已有低位后可能产生进位<br><b>更新</b>：每对 <code>(i,j)</code> 重新计算</td></tr>
    <tr><td><code>p1, p2</code></td><td>int</td><td><b>定义</b>：<code>mul</code> 在 <code>res</code> 中对应的十位、个位下标，<code>p2 = i+j+1</code>、<code>p1 = i+j</code><br><b>维护</b>：下标 <code>i</code> 越靠左（高位）、<code>j</code> 越靠左，乘积贡献越靠高位<br><b>更新</b>：随当前 <code>(i,j)</code> 变化</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：把两个字符串转成 <code>int</code> 再相乘——题面明确禁止，且长度可达 200 位，会溢出。</p>
<p class="thinking-step">2. 重复在哪里？竖式乘法里，每一位都要与另一个数的每一位相乘，再把部分积按位对齐相加。这个「对齐 + 进位」过程可以抽象成数组操作。</p>
<p class="thinking-step">3. 关键观察：<code>num1[i] × num2[j]</code> 的结果（最多两位）应写入结果数组的 <code>res[i+j+1]</code>（个位）和 <code>res[i+j]</code>（十位进位）。开一个长度 <code>m+n</code> 的数组足够存放最终乘积。</p>
<p class="thinking-step">4. 例 <code>"123" × "456"</code>：<code>3×6=18</code> 写入 <code>res[4..5]</code>；<code>3×5=15</code>、<code>2×6=12</code> 等同理累加并进位。全部数位对处理完后，从左到右跳过前导零，拼接成字符串。</p>
<p class="thinking-step">5. 特判：任一串为 <code>"0"</code> 直接返回 <code>"0"</code>；结果全零时也要返回 <code>"0"</code> 而非空串。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>num1 == "0" or num2 == "0"</code>，返回 <code>"0"</code></p>
<p class="code-step">2. 令 <code>m, n = len(num1), len(num2)</code>，初始化 <code>res = [0] * (m + n)</code></p>
<p class="code-step">3. 双重循环：<code>i</code> 从 <code>m-1</code> 到 <code>0</code>，<code>j</code> 从 <code>n-1</code> 到 <code>0</code></p>
<p class="code-step">4. 计算 <code>mul = int(num1[i]) * int(num2[j])</code>，<code>p1 = i+j</code>、<code>p2 = i+j+1</code></p>
<p class="code-step">5. <code>sum = mul + res[p2]</code>，<code>res[p2] = sum % 10</code>，<code>res[p1] += sum // 10</code>（个位落位、进位向高位传递）</p>
<p class="code-step">6. 从左到右跳过前导零，将 <code>res</code> 剩余数位拼接为字符串返回</p>""",
        "code_python": """class Solution:
    def multiply(self, num1: str, num2: str) -> str:
        if num1 == "0" or num2 == "0":
            return "0"
        m, n = len(num1), len(num2)
        res = [0] * (m + n)
        for i in range(m - 1, -1, -1):
            for j in range(n - 1, -1, -1):
                mul = int(num1[i]) * int(num2[j])
                p1, p2 = i + j, i + j + 1
                total = mul + res[p2]
                res[p2] = total % 10
                res[p1] += total // 10
        # 跳过前导零
        start = 0
        while start < len(res) - 1 and res[start] == 0:
            start += 1
        return "".join(str(d) for d in res[start:])""",
        "code_cpp": """class Solution {
public:
    string multiply(string num1, string num2) {
        if (num1 == "0" || num2 == "0") return "0";
        int m = num1.size(), n = num2.size();
        vector<int> res(m + n, 0);
        for (int i = m - 1; i >= 0; i--) {
            for (int j = n - 1; j >= 0; j--) {
                int mul = (num1[i] - '0') * (num2[j] - '0');
                int p1 = i + j, p2 = i + j + 1;
                int total = mul + res[p2];
                res[p2] = total % 10;
                res[p1] += total / 10;
            }
        }
        int start = 0;
        while (start < (int)res.size() - 1 && res[start] == 0) start++;
        string ans;
        for (int k = start; k < (int)res.size(); k++)
            ans += char('0' + res[k]);
        return ans;
    }
};
// 时间 O(m×n)，空间 O(m+n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 下标写反：<code>num1[i]×num2[j]</code> 的个位在 <code>res[i+j+1]</code>、十位进位在 <code>res[i+j]</code>，不是 <code>res[i+j]</code> 存个位。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记累加已有值：应写 <code>total = mul + res[p2]</code>，该位可能已被之前的数位对贡献过。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 前导零处理不当：结果数组首位常为 0，需跳过；但若乘积为 0 必须返回 <code>"0"</code> 而非空字符串。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：乘数为 0</div>
    <code>num1 = "0", num2 = "12345" → "0"</code>（任一侧为 0 即返回 "0"）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单 digit</div>
    <code>num1 = "2", num2 = "3" → "6"</code>（最小非平凡输入）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：含前导零的乘积位</div>
    <code>num1 = "99", num2 = "99" → "9801"</code>（中间结果数组有前导零，输出需跳过）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：长度差大</div>
    <code>num1 = "1", num2 = "99999999999999999999" → "99999999999999999999"</code>（一位数乘大数）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：经典样例</div>
    <code>num1 = "123", num2 = "456" → "56088"</code>
</div>""",
    },
    "wildcard-matching": {
        "type": "二维DP",
        "difficulty": "困难",
        "frontend_id": "44",
        "title": "通配符匹配",
        "time_complexity": "O(m × n)（m、s 长度；n、p 长度）",
        "space_complexity": "O(m × n) / O(n)（可滚动数组优化）",
        "description": """<p>给你一个输入字符串 <code>s</code> 和一个字符模式 <code>p</code>，请你实现一个支持 <code>'?'</code> 和 <code>'*'</code> 匹配规则的通配符匹配：</p>
<ul>
<li><code>'?'</code> 可以匹配任何单个字符。</li>
<li><code>'*'</code> 可以匹配任意字符序列（包括空字符序列）。</li>
</ul>
<p>判定匹配成功的充要条件是：字符模式必须能够 <strong>完全匹配</strong> 输入字符串（而不是部分匹配）。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：s = "aa", p = "a"</div>
    <div class="example-output">输出：false</div>
    <div class="example-explain">"a" 无法匹配 "aa" 整个字符串。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：s = "aa", p = "*"</div>
    <div class="example-output">输出：true</div>
    <div class="example-explain">'*' 可以匹配任意字符串。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：s = "cb", p = "?a"</div>
    <div class="example-output">输出：false</div>
    <div class="example-explain">'?' 可以匹配 'c'，但第二个 'a' 无法匹配 'b'。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>dp[i][j]</code></td><td>bool[][]</td><td><b>定义</b>：<code>s</code> 的前 <code>i</code> 个字符能否被 <code>p</code> 的前 <code>j</code> 个字符<b>完整</b>匹配<br><b>维护</b>：只依赖更小的子问题 <code>dp[i-1][j-1]</code>、<code>dp[i][j-1]</code>、<code>dp[i-1][j]</code><br><b>更新</b>：若 <code>p[j-1]</code> 是普通字符或 <code>'?'</code>，看当前位能否对上并继承 <code>dp[i-1][j-1]</code>；若是 <code>'*'</code>，先尝试「匹配空序列」(<code>dp[i][j-1]</code>)，再尝试「多吃掉 <code>s</code> 的一个字符」(<code>dp[i-1][j]</code>)</td></tr>
    <tr><td><code>i, j</code></td><td>int</td><td><b>定义</b>：分别表示已消耗的 <code>s</code> 前缀长度、<code>p</code> 前缀长度<br><b>维护</b>：<code>i</code> 从 0 到 <code>m</code>，<code>j</code> 从 0 到 <code>n</code> 递增填表<br><b>更新</b>：答案在 <code>dp[m][n]</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：遇到 <code>'*'</code> 就递归枚举「匹配 0 个 / 1 个 / 2 个…」字符，指数级回溯，<code>s=2000, p=2000</code> 会超时。</p>
<p class="thinking-step">2. 重复在哪里？同样的 <code>(i, j)</code>（还剩多少 <code>s</code>、还剩多少 <code>p</code>）会被反复访问——典型重叠子问题。</p>
<p class="thinking-step">3. 子问题定义：「<code>s</code> 的前 <code>i</code> 个能否被 <code>p</code> 的前 <code>j</code> 个完整匹配？」自然落到二维 DP。与正则题不同，这里的 <code>'*'</code> 不绑定前一个字符，可独立匹配任意长度序列。</p>
<p class="thinking-step">4. 难点在 <code>'*'</code>：它可以匹配空（直接看 <code>dp[i][j-1]</code>，跳过这个 <code>*</code>），也可以再多吃 <code>s</code> 的一个字符（看 <code>dp[i-1][j]</code>，<code>*</code> 仍留在模式里继续匹配后续）。</p>
<p class="thinking-step">5. 边界：<code>dp[0][0]=true</code>；空串匹配纯 <code>*</code> 模式时，<code>dp[0][j] = dp[0][j-1]</code>（只有 <code>*</code> 能匹配空序列）。</p>""",
        "code_steps": """<p class="code-step">1. 建表 <code>dp[(m+1)][(n+1)]</code>，<code>dp[0][0]=true</code></p>
<p class="code-step">2. 初始化第 0 行：若 <code>p[j-1]=='*'</code>，则 <code>dp[0][j] = dp[0][j-1]</code>（空串被 <code>*</code> 吃掉）</p>
<p class="code-step">3. 双重循环填表：若 <code>p[j-1]=='*'</code>，<code>dp[i][j] = dp[i][j-1] or dp[i-1][j]</code></p>
<p class="code-step">4. 否则若 <code>p[j-1]=='?'</code> 或 <code>s[i-1]==p[j-1]</code>，<code>dp[i][j] = dp[i-1][j-1]</code></p>
<p class="code-step">5. 返回 <code>dp[m][n]</code></p>""",
        "code_python": """class Solution:
    def isMatch(self, s: str, p: str) -> bool:
        m, n = len(s), len(p)
        # dp[i][j]：s 前 i 个字符能否被 p 前 j 个完整匹配
        dp = [[False] * (n + 1) for _ in range(m + 1)]
        dp[0][0] = True

        # 空串匹配纯 * 模式：* 可匹配空序列
        for j in range(1, n + 1):
            if p[j - 1] == '*':
                dp[0][j] = dp[0][j - 1]

        for i in range(1, m + 1):
            for j in range(1, n + 1):
                if p[j - 1] == '*':
                    # 匹配空序列（跳过 *）或多吃 s 的一个字符
                    dp[i][j] = dp[i][j - 1] or dp[i - 1][j]
                elif p[j - 1] == '?' or s[i - 1] == p[j - 1]:
                    dp[i][j] = dp[i - 1][j - 1]

        return dp[m][n]""",
        "code_cpp": """class Solution {
public:
    bool isMatch(string s, string p) {
        int m = s.size(), n = p.size();
        vector<vector<bool>> dp(m + 1, vector<bool>(n + 1, false));
        dp[0][0] = true;

        for (int j = 1; j <= n; j++) {
            if (p[j - 1] == '*')
                dp[0][j] = dp[0][j - 1];
        }

        for (int i = 1; i <= m; i++) {
            for (int j = 1; j <= n; j++) {
                if (p[j - 1] == '*') {
                    dp[i][j] = dp[i][j - 1] || dp[i - 1][j];
                } else if (p[j - 1] == '?' || s[i - 1] == p[j - 1]) {
                    dp[i][j] = dp[i - 1][j - 1];
                }
            }
        }
        return dp[m][n];
    }
};
// 时间 O(mn)，空间 O(mn)，可滚动数组优化到 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 通配符 <code>'*'</code> 与正则 <code>'*'</code> 不同：它不绑定前一个字符，转移是 <code>dp[i][j-1]</code>（跳过 <code>*</code>）和 <code>dp[i-1][j]</code>（<code>*</code> 继续吃字符），不是 <code>dp[i][j-2]</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 空串行初始化不能漏：像 <code>"***"</code>、<code>"a*b*"</code> 对空串也应为 true，只有 <code>p[j-1]=='*'</code> 时才能 <code>dp[0][j]=dp[0][j-1]</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> <code>'?'</code> 只能匹配<b>一个</b>字符，不能匹配空；写 <code>dp[i][j]=dp[i][j-1]</code> 会误判。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：模式比串长</div>
    <code>s = "aa", p = "a" → false</code>（模式无法覆盖整个串）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单个 * 通吃</div>
    <code>s = "aa", p = "*" → true</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：? 与字面字符</div>
    <code>s = "cb", p = "?a" → false</code>（? 匹配 c，但 a 无法匹配 b）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：空串 + 纯星号</div>
    <code>s = "", p = "***" → true</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：星号夹字符</div>
    <code>s = "adceb", p = "*a*b" → true</code>（* 匹配空，a 匹配 a，* 匹配 dce，b 匹配 b）
</div>""",
    },

    "best-time-to-buy-and-sell-stock": {
        "type": "贪心",
        "difficulty": "简单",
        "frontend_id": "121",
        "title": "买卖股票的最佳时机",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>给定一个数组 <code>prices</code> ，它的第 <code>i</code> 个元素 <code>prices[i]</code> 表示一支给定股票第 <code>i</code> 天的价格。</p>
<p>你只能选择 <strong>某一天</strong> 买入这只股票，并选择在 <strong>未来的某一个不同的日子</strong> 卖出该股票。设计一个算法来计算你所能获取的最大利润。</p>
<p>返回你可以从这笔交易中获取的最大利润。如果你不能获取任何利润，返回 <code>0</code> 。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：prices = [7,1,5,3,6,4]</div>
    <div class="example-output">输出：5</div>
    <div class="example-explain">在第 2 天（股票价格 = 1）的时候买入，在第 5 天（股票价格 = 6）的时候卖出，最大利润 = 6-1 = 5 。注意利润不能是 7-1 = 6，因为卖出价格需要大于买入价格；同时，你不能在买入前卖出股票。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：prices = [7,6,4,3,1]</div>
    <div class="example-output">输出：0</div>
    <div class="example-explain">在这种情况下，没有交易完成，所以最大利润为 0。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>min_price</code></td><td>int</td><td><b>定义</b>：扫描到当前天之前（含当天可选为买入日）见过的最低股价<br><b>维护</b>：从左到右遍历，每步用当前价尝试刷新最小值<br><b>更新</b>：<code>min_price = min(min_price, price)</code>，须在尝试用当天卖出更新答案<b>之前或之后</b>与当天价格比较，保证「先买后卖」</td></tr>
    <tr><td><code>ans</code></td><td>int</td><td><b>定义</b>：至多一笔交易（一次买、一次卖）能获得的最大利润<br><b>维护</b>：初始为 0（允许不买不卖）<br><b>更新</b>：枚举卖出日时 <code>ans = max(ans, price - min_price)</code>，其中 <code>min_price</code> 只能是当天左侧的历史最低价</td></tr>
    <tr><td><code>price</code></td><td>int</td><td><b>定义</b>：循环中当前这一天的股价 <code>prices[i]</code><br><b>维护</b>：<code>for price in prices</code> 从左到右扫描<br><b>更新</b>：每轮先用「历史最低买入价」与当天价算一笔候选利润，再决定是否刷新 <code>min_price</code>（顺序可先更新答案再更新最小值，或先算当日最小买入价为前一日最小再更新答案，二者等价）</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：枚举所有 <code>i &lt; j</code>，利润 <code>prices[j] - prices[i]</code>，取最大，O(n²)。</p>
<p class="thinking-step">2. 重复在哪里？固定卖出日 <code>j</code> 时，最优买入一定是 <code>0..j-1</code> 上的最低价，不必对每个 <code>j</code> 再扫一遍左半边。</p>
<p class="thinking-step">3. 一次扫描：从左到右维护「截至目前最低股价」<code>min_price</code>，每到新的一天，用「今天卖、历史最低买」更新答案。</p>
<p class="thinking-step">4. 这等价于枚举所有合法买卖对，但把内层「找左边最小」压成 O(1) 均摊更新，整体 O(n)。</p>""",
        "code_steps": """<p class="code-step">1. 初始化 <code>ans = 0</code>，<code>min_price = +∞</code>（或第一天的价格）</p>
<p class="code-step">2. 遍历每一天的价格 <code>price</code></p>
<p class="code-step">3. <code>ans = max(ans, price - min_price)</code>（若今天卖出，买入价必是历史最低）</p>
<p class="code-step">4. <code>min_price = min(min_price, price)</code>（为后续天数提供更低买入价候选）</p>
<p class="code-step">5. 返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def maxProfit(self, prices: list[int]) -> int:
        ans = 0
        min_price = float("inf")  # 截至目前见过的最低买入价
        for price in prices:
            ans = max(ans, price - min_price)
            min_price = min(min_price, price)
        return ans""",
        "code_cpp": """class Solution {
public:
    int maxProfit(vector<int>& prices) {
        int ans = 0;
        int minPrice = INT_MAX;  // 截至目前见过的最低买入价
        for (int price : prices) {
            ans = max(ans, price - minPrice);
            minPrice = min(minPrice, price);
        }
        return ans;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 必须先买后卖：枚举时只能用「当前天左侧」的最低价，不能把后面的低价拿来配前面的高价卖。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> <code>ans</code> 初值为 0：全程下跌时应输出 0，不能返回负利润。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 与「可多次买卖」类题目区分：本题至多一笔交易，但一次扫描仍适用；多笔时需不同状态机或贪心策略。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单调递减</div>
    <code>prices = [7,6,4,3,1] → 0</code>（怎么买都会亏，最优是不交易）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：仅两天且上涨</div>
    <code>prices = [1,2] → 1</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：单元素</div>
    <code>prices = [5] → 0</code>（没有「不同的卖出日」）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：价格全相同</div>
    <code>prices = [3,3,3] → 0</code>（无正利润）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：最低点在末尾</div>
    <code>prices = [5,4,3,2] → 0</code>（最低日在最后一天，无法在之后卖出获利）
</div>""",
    },

    "best-time-to-buy-and-sell-stock-ii": {
        "type": "贪心",
        "difficulty": "中等",
        "frontend_id": "122",
        "title": "买卖股票的最佳时机 II",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>给你一个整数数组 <code>prices</code>，其中 <code>prices[i]</code> 表示某支股票第 <code>i</code> 天的价格。</p>
<p>在每一天，你可以决定是否购买和/或出售股票。你在任何时候 <strong>最多</strong> 只能持有 <strong>一股</strong> 股票。然而，你可以在 <strong>同一天</strong> 多次买卖该股票，但要确保你持有的股票不超过一股。</p>
<p>返回你能获得的 <strong>最大</strong> 利润。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：prices = [7,1,5,3,6,4]</div>
    <div class="example-output">输出：7</div>
    <div class="example-explain">第 2 天（价 1）买、第 3 天（价 5）卖，利润 4；第 4 天（价 3）买、第 5 天（价 6）卖，利润 3；合计 7。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：prices = [1,2,3,4,5]</div>
    <div class="example-output">输出：4</div>
    <div class="example-explain">第 1 天买入、第 5 天卖出，利润 5-1=4。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：prices = [7,6,4,3,1]</div>
    <div class="example-output">输出：0</div>
    <div class="example-explain">全程下跌，不参与交易最优，利润为 0。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>ans</code></td><td>int</td><td><b>定义</b>：在允许多笔交易、同时最多持有 1 股的前提下，累计可获得的最大利润<br><b>维护</b>：初值 0；只累加「正利润」的价差片段<br><b>更新</b>：相邻两天价差为正时 <code>ans += prices[i] - prices[i-1]</code>（等价于吃掉每一段上涨）</td></tr>
    <tr><td><code>prices[i]</code></td><td>int</td><td><b>定义</b>：第 <code>i</code> 天的股价，与前一天比较刻画「本日相对昨日的涨跌」<br><b>维护</b>：从左到右扫描，仅需相邻两天 <code>(i-1, i)</code><br><b>更新</b>：当 <code>prices[i] &gt; prices[i-1]</code> 时，认为在昨日买、今日卖能无风险地赚到这段涨幅</td></tr>
    <tr><td><code>diff</code></td><td>int</td><td><b>定义</b>：单日边际利润 <code>diff = prices[i] - prices[i-1]</code><br><b>维护</b>：每步只依赖当前与前一价格，不需显式记录持仓<br><b>更新</b>：<code>if diff &gt; 0: ans += diff</code>；下跌或持平则 <code>diff ≤ 0</code> 不累加</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：枚举起买、止卖日组合（多笔、不重叠且先买后卖），状态空间巨大，O(2ⁿ) 级，不可行。</p>
<p class="thinking-step">2. 重复在哪里？任意一笔跨多天的盈利 <code>prices[sell] - prices[buy]</code>，可拆成连续若干天「昨日买、今日卖」的价差之和，且只有上涨日贡献正利润。</p>
<p class="thinking-step">3. 贪心关键：最大化总利润 ⇔ 把所有<b>相邻上涨</b>的价差全部收入囊中——下跌日不买不卖，等价于跳过负贡献。</p>
<p class="thinking-step">4. 与 #121 对比：#121 至多一笔；本题可多次交易，但「同一天先卖后买」允许，故每一段上涨都能独立结算，一次扫描累加即可。</p>
<p class="thinking-step">5. 等价 DP 视角：<code>hold / cash</code> 两状态转移也能 O(n)，但贪心累加相邻正差更短、更直观。</p>""",
        "code_steps": """<p class="code-step">1. 初始化 <code>ans = 0</code></p>
<p class="code-step">2. 从下标 1 遍历到 <code>n-1</code></p>
<p class="code-step">3. 计算 <code>diff = prices[i] - prices[i-1]</code></p>
<p class="code-step">4. 若 <code>diff &gt; 0</code>，则 <code>ans += diff</code></p>
<p class="code-step">5. 返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def maxProfit(self, prices: list[int]) -> int:
        ans = 0
        for i in range(1, len(prices)):
            diff = prices[i] - prices[i - 1]
            if diff > 0:
                ans += diff
        return ans""",
        "code_cpp": """class Solution {
public:
    int maxProfit(vector<int>& prices) {
        int ans = 0;
        for (int i = 1; i < (int)prices.size(); i++) {
            int diff = prices[i] - prices[i - 1];
            if (diff > 0) {
                ans += diff;
            }
        }
        return ans;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 勿与 #121 混淆：本题可多笔交易，不能只用「全局最低买一次」；要把每段上涨都算上。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 只有 <code>diff &gt; 0</code> 才累加；持平或下跌不加，否则会做出「高买低卖」的负利润。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 循环从 <code>i=1</code> 开始：单元素数组无相邻日，应直接返回 0。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单天</div>
    <code>prices = [3] → 0</code>（无法完成买卖）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单调上涨</div>
    <code>prices = [1,2,3,4,5] → 4</code>（等价于 1 买 5 卖，或逐日吃差）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：单调下跌</div>
    <code>prices = [7,6,4,3,1] → 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：震荡上升</div>
    <code>prices = [7,1,5,3,6,4] → 7</code>（多段上涨：1→5、3→6）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：相邻持平</div>
    <code>prices = [2,2,3] → 1</code>（0 差不累加，仅 2→3 贡献 1）
</div>""",
    },

    "best-time-to-buy-and-sell-stock-iii": {
        "type": "一维DP",
        "difficulty": "困难",
        "frontend_id": "123",
        "title": "买卖股票的最佳时机 III",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>给定一个数组，它的第 <code>i</code> 个元素是一支给定的股票在第 <code>i</code> 天的价格。</p>
<p>设计一个算法来计算你所能获取的最大利润。你最多可以完成 <strong>两笔</strong> 交易。</p>
<p><strong>注意：</strong>你不能同时参与多笔交易（你必须在再次购买前出售掉之前的股票）。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：prices = [3,3,5,0,0,3,1,4]</div>
    <div class="example-output">输出：6</div>
    <div class="example-explain">第 4 天（价 0）买入、第 6 天（价 3）卖出，利润 3；第 7 天（价 1）买入、第 8 天（价 4）卖出，利润 3；合计 6。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：prices = [1,2,3,4,5]</div>
    <div class="example-output">输出：4</div>
    <div class="example-explain">一次交易 1 买 5 卖即可达上限 4；两笔限额并未迫使拆成更低利润。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：prices = [7,6,4,3,1]</div>
    <div class="example-output">输出：0</div>
    <div class="example-explain">全程下跌，不交易最优。</div>
</div>
<div class="example-block">
    <h4>示例 4</h4>
    <div class="example-input">输入：prices = [1]</div>
    <div class="example-output">输出：0</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>buy1</code></td><td>int</td><td><b>定义</b>：完成第 1 笔买入后，为使「第 1 次卖出」利润最大的最优买入价（等价于历史上最低价）<br><b>维护</b>：扫过 <code>prices[0..i]</code> 后，<code>buy1 = min(此前 buy1, prices[i])</code><br><b>更新</b>：每遇到更低股价就降低 <code>buy1</code></td></tr>
    <tr><td><code>sell1</code></td><td>int</td><td><b>定义</b>：至多完成 1 笔交易时，到当前日可获得的最大利润<br><b>维护</b>：<code>sell1 = max(sell1, prices[i] - buy1)</code><br><b>更新</b>：每天用当前价尝试「在 buy1 买入、今日卖出」并取历史最优</td></tr>
    <tr><td><code>buy2</code></td><td>int</td><td><b>定义</b>：在第 1 笔利润已锁定为 <code>sell1</code> 的前提下，第 2 笔买入的<strong>最小净成本</strong>（二次买入价减去已赚的 sell1）<br><b>维护</b>：<code>buy2 = min(buy2, prices[i] - sell1)</code><br><b>更新</b>：sell1 越大，二次买入的「有效成本」越低</td></tr>
    <tr><td><code>sell2</code></td><td>int</td><td><b>定义</b>：至多完成 2 笔交易时，到当前日可获得的最大总利润（最终答案）<br><b>维护</b>：<code>sell2 = max(sell2, prices[i] - buy2)</code><br><b>更新</b>：在二次买入成本为 buy2 时，用今日价尝试完成第 2 笔卖出</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：枚举两笔不相交交易的买/卖日四元组，或 DFS 所有买卖序列；交易日多时至 O(n⁴) 或指数级，不可行。</p>
<p class="thinking-step">2. 重复在哪里？「到第 i 天、已用 k 笔交易、当前持仓/现金」是经典子问题——与 #121（k=1）一脉相承，本题 k=2。</p>
<p class="thinking-step">3. 压缩状态：只需四个标量——第一次买/卖的最优、在第一次利润确定后第二次买/卖的最优；扫描顺序上 sell1 先于 buy2 更新，保证两笔不交叠。</p>
<p class="thinking-step">4. 与 #122 对比：#122 可无限笔且贪心吃相邻涨幅；本题至多两笔，不能把全部上涨段都拆开，必须用 DP 在「一笔 vs 两笔」间权衡。</p>
<p class="thinking-step">5. 边界：0 笔或 1 笔交易也可能最优，<code>sell2</code> 初值 0、且始终 <code>max</code> 更新，自然涵盖「只做一笔」或「不做」。</p>""",
        "code_steps": """<p class="code-step">1. 初始化 <code>buy1 = prices[0]</code>，<code>sell1 = sell2 = 0</code>，<code>buy2 = prices[0]</code>（与首价对齐，稍后会被 <code>min</code> 修正）</p>
<p class="code-step">2. 从 <code>i=1</code> 到 <code>n-1</code> 扫描 <code>prices[i]</code></p>
<p class="code-step">3. 更新第一笔：<code>buy1 = min(buy1, price)</code>，<code>sell1 = max(sell1, price - buy1)</code></p>
<p class="code-step">4. 更新第二笔：<code>buy2 = min(buy2, price - sell1)</code>，<code>sell2 = max(sell2, price - buy2)</code></p>
<p class="code-step">5. 返回 <code>sell2</code></p>""",
        "code_python": """class Solution:
    def maxProfit(self, prices: list[int]) -> int:
        if not prices:
            return 0
        buy1 = buy2 = prices[0]
        sell1 = sell2 = 0
        for price in prices[1:]:
            buy1 = min(buy1, price)
            sell1 = max(sell1, price - buy1)
            buy2 = min(buy2, price - sell1)
            sell2 = max(sell2, price - buy2)
        return sell2""",
        "code_cpp": """class Solution {
public:
    int maxProfit(vector<int>& prices) {
        if (prices.empty()) return 0;
        int buy1 = prices[0], buy2 = prices[0];
        int sell1 = 0, sell2 = 0;
        for (int i = 1; i < (int)prices.size(); i++) {
            int price = prices[i];
            buy1 = min(buy1, price);
            sell1 = max(sell1, price - buy1);
            buy2 = min(buy2, price - sell1);
            sell2 = max(sell2, price - buy2);
        }
        return sell2;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 状态更新顺序：同一轮里应先推 <code>sell1</code> 再算 <code>buy2</code>，否则会把「尚未发生的第一次卖出」混进第二笔。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 勿直接套用 #122 的相邻正差累加：两笔上限会漏掉「一段大跌后两段独立上涨」这类最优划分。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> <code>buy2 = price - sell1</code> 可能为负：这是净成本，<code>min</code> 保留更小（更有利）的二次买入时机，不要当成非法。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单元素</div>
    <code>prices = [1] → 0</code>（无法完成买卖）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单调上涨</div>
    <code>prices = [1,2,3,4,5] → 4</code>（一笔即最优，sell2 与 sell1 同为 4）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：单调下跌</div>
    <code>prices = [7,6,4,3,1] → 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：两笔分离峰值</div>
    <code>prices = [3,3,5,0,0,3,1,4] → 6</code>（0 附近买、两段各赚 3）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：第二笔无益</div>
    <code>prices = [1,5] → 4</code>（只做一笔；sell2 不会低于 sell1 逻辑下的最优）
</div>""",
    },

    "binary-tree-maximum-path-sum": {
        "type": "树后序递归",
        "difficulty": "困难",
        "frontend_id": "124",
        "title": "二叉树中的最大路径和",
        "time_complexity": "O(n)",
        "space_complexity": "O(h)",
        "description": """<p>二叉树中的<strong>路径</strong>被定义为一条节点序列，序列中每对相邻节点之间都存在一条边。同一个节点在一条路径序列中<strong>至多出现一次</strong>。该路径<strong>至少包含一个</strong>节点，且不一定经过根节点。</p>
<p><strong>路径和</strong>是路径中各节点值的总和。</p>
<p>给你一个二叉树的根节点 <code>root</code>，返回其<strong>最大路径和</strong>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：root = [1,2,3]</div>
    <div class="example-output">输出：6</div>
    <div class="example-explain">最优路径是 2 → 1 → 3，路径和为 2 + 1 + 3 = 6。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：root = [-10,9,20,null,null,15,7]</div>
    <div class="example-output">输出：42</div>
    <div class="example-explain">最优路径是 15 → 20 → 7，路径和为 15 + 20 + 7 = 42（不经过根 -10）。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>ans</code></td><td>int</td><td><b>定义</b>：遍历全树过程中见到的、以某节点为<strong>拐点</strong>（向左拐、向右拐）的路径和最大值<br><b>维护</b>：每访问一个节点，用 <code>左贡献+root.val+右贡献</code> 尝试刷新 <code>ans</code><br><b>更新</b>：<code>ans = max(ans, left_gain + root.val + right_gain)</code></td></tr>
    <tr><td><code>gain(root)</code></td><td>int</td><td><b>定义</b>：从 <code>root</code> 出发、<strong>向下</strong>延伸的「单侧」最大路径和（父节点只能用这一条链，不能左右分叉）<br><b>维护</b>：后序先拿左右子树返回值 <code>gain(left)</code>、<code>gain(right)</code>，负贡献裁成 0<br><b>更新</b>：返回 <code>root.val + max(left_gain, right_gain)</code> 给父节点</td></tr>
    <tr><td><code>left_gain</code> / <code>right_gain</code></td><td>int</td><td><b>定义</b>：当前节点左/右子树向上能贡献的最大路径和（不含当前节点）<br><b>维护</b>：<code>max(0, gain(child))</code>：子链为负则不作为拐点的一侧<br><b>更新</b>：仅在本层算 <code>ans</code> 与返回值时使用，不向上传递分叉信息</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：枚举任意两点之间的简单路径，对每条路径求和；点对数量 O(n²)、路径长度 O(n)，总体 O(n³) 或更糟，大树不可行。</p>
<p class="thinking-step">2. 重复在哪里？固定「路径上最高的拐点节点」后，这条路径 = 左子树某条向下链 + 拐点值 + 右子树某条向下链——左右两侧的最大向下贡献对每个节点只需求一次。</p>
<p class="thinking-step">3. 树形 DP / 后序：子问题「从某节点向下延伸的最大路径和」可递归；在当前节点用左右贡献拼出「经过该拐点」的候选答案，再向父节点只返回<strong>单侧</strong>最优（不能带分叉）。</p>
<p class="thinking-step">4. 负值节点：子链贡献若为负，当作 0 丢弃即可（路径不必硬走该子树）；单节点路径至少包含一个节点，全局 <code>ans</code> 初值需覆盖全负树（如 <code>root.val</code> 或 <code>-inf</code>）。</p>
<p class="thinking-step">5. 与 #543 直径、#112 路径和的区别：本题路径可从任意节点到任意节点、权重可为负；拐点模型天然处理「不经过根」的最优解（示例 2）。</p>""",
        "code_steps": """<p class="code-step">1. 用成员 <code>self.ans</code> 记录全局最大路径和（初值可为负无穷或首节点值）</p>
<p class="code-step">2. 定义 <code>gain(node)</code>：空节点返回 0；否则后序计算左右子 <code>gain</code></p>
<p class="code-step">3. <code>left_gain = max(0, gain(left))</code>，<code>right_gain = max(0, gain(right))</code></p>
<p class="code-step">4. 用 <code>left_gain + node.val + right_gain</code> 更新 <code>self.ans</code></p>
<p class="code-step">5. 向父返回 <code>node.val + max(left_gain, right_gain)</code>（单侧向下延伸）</p>
<p class="code-step">6. 对 <code>root</code> 调用 <code>gain</code> 后返回 <code>self.ans</code></p>""",
        "code_python": """class Solution:
    def maxPathSum(self, root: TreeNode | None) -> int:
        self.ans = -10**9

        def gain(node: TreeNode | None) -> int:
            if not node:
                return 0
            left = max(0, gain(node.left))
            right = max(0, gain(node.right))
            self.ans = max(self.ans, left + node.val + right)
            return node.val + max(left, right)

        gain(root)
        return self.ans""",
        "code_cpp": """class Solution {
    int ans = INT_MIN;

    int gain(TreeNode* node) {
        if (!node) return 0;
        int left = max(0, gain(node->left));
        int right = max(0, gain(node->right));
        ans = max(ans, left + node->val + right);
        return node->val + max(left, right);
    }

public:
    int maxPathSum(TreeNode* root) {
        gain(root);
        return ans;
    }
};
// 时间 O(n)，空间 O(h)（递归栈，h 为树高）""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 向父节点返回时只能带<strong>单侧</strong>子树：<code>node.val + max(left, right)</code>，不能把 <code>left+right</code> 传上去，否则父层会重复分叉。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 全局答案必须用「拐点公式」<code>left+val+right</code> 更新，不能只用返回值 <code>gain(root)</code>——根不一定是拐点（示例 2 最优路径不经过根）。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 节点值可为负：<code>max(0, gain(child))</code> 表示「子链为负则不要」；若整树皆负，<code>ans</code> 应为其中最大节点值，勿用 0 当初值。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单节点</div>
    <code>root = [5] → 5</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：全负</div>
    <code>root = [-3,-1,-2] → -1</code>（选最大单节点）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：一侧为空</div>
    <code>root = [2,-1] → 2</code>（不走向负左子）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：题目示例 2</div>
    <code>root = [-10,9,20,null,null,15,7] → 42</code>（拐点在 20）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：长链 vs 短拐</div>
    <code>root = [1,2,null,3] → 6</code>（路径 3→2→1 或含拐点的组合，注意负贡献裁剪）
</div>""",
    },

    "jump-game-ii": {
        "type": "贪心",
        "difficulty": "中等",
        "frontend_id": "45",
        "title": "跳跃游戏 II",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>给定一个长度为 <code>n</code> 的 <strong>0 索引</strong>整数数组 <code>nums</code>。初始位置在下标 0。</p>
<p>每个元素 <code>nums[i]</code> 表示从索引 <code>i</code> 向后跳转的最大长度。换句话说，如果你在索引 <code>i</code> 处，你可以跳转到任意 <code>(i + j)</code> 处：</p>
<ul>
<li><code>0 &lt;= j &lt;= nums[i]</code> 且</li>
<li><code>i + j &lt; n</code></li>
</ul>
<p>返回到达 <code>n - 1</code> 的最小跳跃次数。测试用例保证可以到达 <code>n - 1</code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [2,3,1,1,4]</div>
    <div class="example-output">输出：2</div>
    <div class="example-explain">跳到最后一个位置的最小跳跃数是 2。从下标 0 跳到下标 1（跳 1 步），再跳 3 步到达最后一个位置。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [2,3,0,1,4]</div>
    <div class="example-output">输出：2</div>
    <div class="example-explain">与示例 1 类似，最小跳跃次数为 2。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>steps</code></td><td>int</td><td><b>定义</b>：从起点到当前「跳跃层」已使用的最小跳跃次数<br><b>维护</b>：当扫描指针 <code>i</code> 触及当前层右边界 <code>end</code> 时，说明必须再跳一层，<code>steps += 1</code><br><b>更新</b>：循环结束后 <code>steps</code> 即为到达 <code>n-1</code> 的最少跳跃数</td></tr>
    <tr><td><code>end</code></td><td>int</td><td><b>定义</b>：仅用当前 <code>steps</code> 次跳跃所能到达的最远下标（当前层的右边界）<br><b>维护</b>：初始 <code>end=0</code>；每当 <code>i==end</code> 完成一层扫描后，令 <code>end = farthest</code> 扩展到下一层<br><b>更新</b>：<code>end</code> 单调不减，且题目保证可达，最终会 ≥ <code>n-1</code></td></tr>
    <tr><td><code>farthest</code></td><td>int</td><td><b>定义</b>：在<b>当前层</b>内任取起点再跳一步，能到达的最远下标（下一层的候选右边界）<br><b>维护</b>：遍历 <code>i ∈ [0, end]</code> 时持续 <code>farthest = max(farthest, i + nums[i])</code><br><b>更新</b>：一层扫完时把 <code>farthest</code> 赋给 <code>end</code>，作为下一层边界</td></tr>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：从左到右扫描的下标，代表「当前层里正在考察的落脚点」<br><b>维护</b>：<code>for i in range(n-1)</code>，最后一格无需再跳<br><b>更新</b>：每轮用 <code>nums[i]</code> 更新 <code>farthest</code>，并在 <code>i==end</code> 时结算一层</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：从每个位置 DFS/BFS 枚举所有合法跳跃路径，记录到达 <code>n-1</code> 的最短路径，状态空间指数级，<code>n=10⁴</code> 会超时。</p>
<p class="thinking-step">2. 重复在哪里？「到位置 <code>i</code> 最少几步」会被反复计算——典型 DP：<code>dp[i] = min(dp[j]+1)</code> 对所有 <code>j&lt;i</code> 且 <code>j+nums[j]≥i</code>，朴素 O(n²)。</p>
<p class="thinking-step">3. 换个视角：不是「到某点最少几步」，而是按<b>跳跃次数分层</b>——第 0 跳能覆盖 <code>[0..end₀]</code>，在第 0 跳可达范围内再跳一次能覆盖 <code>[0..end₁]</code>……层数就是答案。</p>
<p class="thinking-step">4. 贪心关键：扫描当前层 <code>[0..end]</code> 时只需维护「再跳一步最远能到哪」<code>farthest</code>；当 <code>i</code> 扫到本层右边界 <code>end</code>，说明下一跳不可避免，<code>steps++</code> 并把 <code>end</code> 扩展到 <code>farthest</code>。</p>
<p class="thinking-step">5. 正确性直觉：在当前层内无论从哪里再跳，最远不超过 <code>farthest</code>；推迟增加 <code>steps</code> 不会让下一层边界更大，因此在 <code>i==end</code> 时结算一层是最优的。</p>""",
        "code_steps": """<p class="code-step">1. 初始化 <code>steps=0, end=0, farthest=0</code></p>
<p class="code-step">2. 遍历 <code>i</code> 从 0 到 <code>n-2</code>（最后一格不必再跳）</p>
<p class="code-step">3. 更新 <code>farthest = max(farthest, i + nums[i])</code></p>
<p class="code-step">4. 若 <code>i == end</code>：说明当前层扫完，<code>steps += 1</code>，<code>end = farthest</code></p>
<p class="code-step">5. 返回 <code>steps</code></p>""",
        "code_python": """class Solution:
    def jump(self, nums: List[int]) -> int:
        steps = 0
        end = 0          # 当前跳跃次数能到达的最远下标
        farthest = 0     # 下一跳能到达的最远下标
        for i in range(len(nums) - 1):
            farthest = max(farthest, i + nums[i])
            if i == end:
                steps += 1
                end = farthest
        return steps""",
        "code_cpp": """class Solution {
public:
    int jump(vector<int>& nums) {
        int steps = 0, end = 0, farthest = 0;
        for (int i = 0; i < nums.size() - 1; i++) {
            farthest = max(farthest, i + nums[i]);
            if (i == end) {
                steps++;
                end = farthest;
            }
        }
        return steps;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 循环应到 <code>n-2</code> 而非 <code>n-1</code>：已在最后一格时无需再跳，多扫一轮可能多计一次 <code>steps</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 本题求<b>最少跳跃次数</b>，与 #55「跳跃游戏」（判断能否到达）不同；能到达时最少步数贪心有效，不能混用「能跳就跳最远」的写法。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 必须在 <code>i == end</code> 时再 <code>steps++</code>，而不是每更新 <code>farthest</code> 就加；否则把「层内扫描」和「结算一层」混在一起会算错。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单元素</div>
    <code>nums = [0] → 0</code>（已在终点，无需跳跃）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：一步直达</div>
    <code>nums = [2, 1] → 1</code>（从下标 0 直接跳到末尾）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：必须分段跳</div>
    <code>nums = [1, 1, 1, 1] → 3</code>（每次最多跳 1，需 3 次）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：含零步长</div>
    <code>nums = [2, 3, 0, 1, 4] → 2</code>（中间 0 不影响层边界扩展）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：大跨度</div>
    <code>nums = [5, 4, 3, 2, 1] → 1</code>（第一步即可覆盖全程）
</div>""",
    },

    "permutations": {
        "type": "回溯",
        "difficulty": "中等",
        "frontend_id": "46",
        "title": "全排列",
        "time_complexity": "O(n × n!)",
        "space_complexity": "O(n)（递归栈 + used，不计输出）",
        "description": """<p>给定一个不含重复数字的数组 <code>nums</code>，返回其 <strong>所有可能的全排列</strong>。你可以 <strong>按任意顺序</strong> 返回答案。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [1,2,3]</div>
    <div class="example-output">输出：[[1,2,3],[1,3,2],[2,1,3],[2,3,1],[3,1,2],[3,2,1]]</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [0,1]</div>
    <div class="example-output">输出：[[0,1],[1,0]]</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：nums = [1]</div>
    <div class="example-output">输出：[[1]]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>path</code></td><td>list&lt;int&gt;</td><td><b>定义</b>：当前正在构造的排列前缀（已选数字的有序序列）<br><b>维护</b>：每进入一层递归，从 <code>nums</code> 中选一个尚未使用的数追加到末尾<br><b>更新</b>：递归返回后 <code>pop</code> 撤销选择，保证兄弟分支从同一前缀出发</td></tr>
    <tr><td><code>used</code></td><td>list&lt;bool&gt;</td><td><b>定义</b>：长度 <code>n</code> 的标记数组，<code>used[i]</code> 表示 <code>nums[i]</code> 是否已在 <code>path</code> 中<br><b>维护</b>：选 <code>nums[i]</code> 前置 <code>used[i]=True</code>，回溯时恢复 <code>False</code><br><b>更新</b>：保证每个数字在全排列中恰好出现一次，避免重复选取</td></tr>
    <tr><td><code>ans</code></td><td>list&lt;list&lt;int&gt;&gt;</td><td><b>定义</b>：所有合法全排列的集合<br><b>维护</b>：当 <code>len(path) == n</code> 时，将 <code>path[:]</code> 的副本加入<br><b>更新</b>：每到达一棵 DFS 叶子追加一次；中途不收集半成品</td></tr>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：当前层尝试选取的 <code>nums</code> 下标<br><b>维护</b>：<code>for i in range(n)</code>，跳过 <code>used[i]</code> 为真的位置<br><b>更新</b>：同一层按固定顺序枚举候选，自然覆盖所有排列且不重复</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：用 <code>itertools.permutations</code> 或三重循环硬枚举所有排列——思路对，但面试要写 DFS，且要理解为何能剪枝、如何回溯。</p>
<p class="thinking-step">2. 重复在哪里？构造排列时，「已选前缀 + 剩余可选数字」这一状态会被反复访问；若允许同一数字选两次，会产生重复元素或非法排列。</p>
<p class="thinking-step">3. 优化成回溯：用 <code>path</code> 记录当前前缀，用 <code>used[i]</code> 标记 <code>nums[i]</code> 是否已入选；每层从 0 到 n-1 扫描，跳过已用下标。</p>
<p class="thinking-step">4. 终止条件：<code>len(path) == n</code> 时得到一个完整排列，将 <code>path[:]</code> 加入 <code>ans</code>；否则对每个未使用的 <code>nums[i]</code>：标记 → 追加 → 递归 → 撤销。</p>
<p class="thinking-step">5. 题目保证元素互不相同，因此不需要「同层去重」；<code>n ≤ 6</code>，<code>n!</code> 最多 720，回溯完全可行。也可交换法原地生成，但 <code>used</code> 数组更直观。</p>""",
        "code_steps": """<p class="code-step">1. 初始化 <code>ans = []</code>，<code>used = [False] * n</code>，空列表 <code>path</code></p>
<p class="code-step">2. 定义 DFS <code>backtrack()</code>：若 <code>len(path) == n</code>，将 <code>path[:]</code> 加入 <code>ans</code> 并返回</p>
<p class="code-step">3. 遍历 <code>i ∈ [0, n)</code>：若 <code>used[i]</code> 为真则跳过</p>
<p class="code-step">4. 选择 <code>nums[i]</code>：<code>used[i]=True</code>，<code>path.append(nums[i])</code>，递归 <code>backtrack()</code>，再 <code>path.pop()</code> 且 <code>used[i]=False</code></p>
<p class="code-step">5. 从 <code>backtrack()</code> 启动，返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def permute(self, nums: List[int]) -> List[List[int]]:
        ans: List[List[int]] = []
        n = len(nums)
        used = [False] * n
        path: List[int] = []

        def backtrack() -> None:
            if len(path) == n:
                ans.append(path[:])
                return
            for i in range(n):
                if used[i]:
                    continue
                used[i] = True
                path.append(nums[i])
                backtrack()
                path.pop()
                used[i] = False

        backtrack()
        return ans""",
        "code_cpp": """class Solution {
public:
    vector<vector<int>> permute(vector<int>& nums) {
        vector<vector<int>> ans;
        vector<int> path;
        vector<bool> used(nums.size(), false);

        function<void()> dfs = [&]() {
            if (path.size() == nums.size()) {
                ans.push_back(path);
                return;
            }
            for (int i = 0; i < (int)nums.size(); i++) {
                if (used[i]) continue;
                used[i] = true;
                path.push_back(nums[i]);
                dfs();
                path.pop_back();
                used[i] = false;
            }
        };

        dfs();
        return ans;
    }
};
// 时间 O(n × n!)，空间 O(n)（递归栈 + used，不计输出）""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 收集答案时必须存 <code>path[:]</code>（或 C++ 里 <code>push_back(path)</code> 副本），不能直接 <code>append(path)</code>——否则 <code>ans</code> 里全是同一可变对象的引用。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 回溯不撤销：递归返回后必须 <code>pop</code> 并恢复 <code>used[i]</code>，否则后续分支会带着脏状态，漏解或重复。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 本题元素互不相同，同层不需要「跳过相同值」；若改成 <code>permutations-ii</code>（含重复数字），才要在同层对相同 <code>nums[i]</code> 去重。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单元素</div>
    <code>nums = [1] → [[1]]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：两个元素</div>
    <code>nums = [0,1] → [[0,1],[1,0]]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：三个元素</div>
    <code>nums = [1,2,3] → 6 种排列</code>（3! = 6）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：含负数</div>
    <code>nums = [-1,0,1] → 6 种排列</code>（符号不影响回溯逻辑）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：最大规模</div>
    <code>n = 6 → 720 种排列</code>（仍在题目数据范围内）
</div>""",
    },

    "permutations-ii": {
        "type": "回溯",
        "difficulty": "中等",
        "frontend_id": "47",
        "title": "全排列 II",
        "time_complexity": "O(n × n!)",
        "space_complexity": "O(n)（递归栈 + used，不计输出）",
        "description": """<p>给定一个可包含重复数字的序列 <code>nums</code>，<strong>按任意顺序</strong> 返回所有<strong>不重复</strong>的全排列。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [1,1,2]</div>
    <div class="example-output">输出：[[1,1,2],[1,2,1],[2,1,1]]</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [1,2,3]</div>
    <div class="example-output">输出：[[1,2,3],[1,3,2],[2,1,3],[2,3,1],[3,1,2],[3,2,1]]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>nums</code></td><td>list&lt;int&gt;</td><td><b>定义</b>：输入数组（可能含重复元素）<br><b>维护</b>：回溯前先 <code>sort(nums)</code>，让相同数字相邻<br><b>更新</b>：排序后才能在同一 DFS 层用「相邻相等」规则剪枝，避免重复排列</td></tr>
    <tr><td><code>path</code></td><td>list&lt;int&gt;</td><td><b>定义</b>：当前正在构造的排列前缀<br><b>维护</b>：每层从未使用的 <code>nums[i]</code> 中选一个追加到末尾<br><b>更新</b>：递归返回后 <code>pop</code> 撤销，保证兄弟分支从同一前缀出发</td></tr>
    <tr><td><code>used</code></td><td>list&lt;bool&gt;</td><td><b>定义</b>：长度 <code>n</code> 的标记数组，<code>used[i]</code> 表示 <code>nums[i]</code> 是否已在 <code>path</code> 中<br><b>维护</b>：选 <code>nums[i]</code> 前置 <code>used[i]=True</code>，回溯时恢复 <code>False</code><br><b>更新</b>：保证每个下标最多用一次；配合排序实现同层去重</td></tr>
    <tr><td><code>ans</code></td><td>list&lt;list&lt;int&gt;&gt;</td><td><b>定义</b>：所有不重复全排列的集合<br><b>维护</b>：当 <code>len(path) == n</code> 时，将 <code>path[:]</code> 副本加入<br><b>更新</b>：每到达一棵 DFS 叶子追加一次</td></tr>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：当前层尝试选取的 <code>nums</code> 下标<br><b>维护</b>：<code>for i in range(n)</code>，跳过已用及同层重复值<br><b>更新</b>：若 <code>nums[i]==nums[i-1]</code> 且 <code>used[i-1]</code> 为假，说明同层已枚举过该值，直接 <code>continue</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：沿用 #46 全排列的 DFS + <code>used</code> 回溯——能枚举所有排列，但 <code>nums</code> 有重复时，会产出重复结果，例如 <code>[1,1,2]</code> 会多次得到 <code>[1,1,2]</code>。</p>
<p class="thinking-step">2. 重复在哪里？不是「状态」重复，而是「排列结果」重复：两个相同的 <code>1</code> 互换位置，得到的序列一样。需要在搜索树同层剪掉「选相同值但来自不同下标」的等价分支。</p>
<p class="thinking-step">3. 关键观察：先 <code>sort(nums)</code>，同一层 DFS 中，若 <code>nums[i] == nums[i-1]</code> 且左边的 <code>nums[i-1]</code> 本轮还没用（<code>not used[i-1]</code>），说明同层已经用「第一个 1」试过这条路，再选「第二个 1」只会重复。</p>
<p class="thinking-step">4. 剪枝条件 <code>i &gt; 0 and nums[i] == nums[i-1] and not used[i-1]</code>：保证相同数字按排序后的下标顺序被使用（先选靠前的副本），从而同层只保留一种选法。</p>
<p class="thinking-step">5. 终止与回溯不变：<code>len(path)==n</code> 收集答案；否则对每个合法 <code>i</code>：标记 → 追加 → 递归 → 撤销。<code>n ≤ 8</code>，剪枝后规模仍可控。</p>""",
        "code_steps": """<p class="code-step">1. 将 <code>nums</code> 排序；初始化 <code>ans</code>、<code>used = [False]*n</code>、空 <code>path</code></p>
<p class="code-step">2. 定义 DFS <code>backtrack()</code>：若 <code>len(path) == n</code>，将 <code>path[:]</code> 加入 <code>ans</code> 并返回</p>
<p class="code-step">3. 遍历 <code>i ∈ [0, n)</code>：若 <code>used[i]</code> 为真则跳过</p>
<p class="code-step">4. 同层去重：若 <code>i &gt; 0 and nums[i] == nums[i-1] and not used[i-1]</code>，<code>continue</code></p>
<p class="code-step">5. 选择 <code>nums[i]</code>：<code>used[i]=True</code>，<code>path.append(nums[i])</code>，递归，再 <code>pop</code> 并 <code>used[i]=False</code></p>
<p class="code-step">6. 启动 <code>backtrack()</code>，返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def permuteUnique(self, nums: List[int]) -> List[List[int]]:
        nums.sort()
        ans: List[List[int]] = []
        n = len(nums)
        used = [False] * n
        path: List[int] = []

        def backtrack() -> None:
            if len(path) == n:
                ans.append(path[:])
                return
            for i in range(n):
                if used[i]:
                    continue
                if i > 0 and nums[i] == nums[i - 1] and not used[i - 1]:
                    continue
                used[i] = True
                path.append(nums[i])
                backtrack()
                path.pop()
                used[i] = False

        backtrack()
        return ans""",
        "code_cpp": """class Solution {
public:
    vector<vector<int>> permuteUnique(vector<int>& nums) {
        sort(nums.begin(), nums.end());
        vector<vector<int>> ans;
        vector<int> path;
        vector<bool> used(nums.size(), false);

        function<void()> dfs = [&]() {
            if (path.size() == nums.size()) {
                ans.push_back(path);
                return;
            }
            for (int i = 0; i < (int)nums.size(); i++) {
                if (used[i]) continue;
                if (i > 0 && nums[i] == nums[i - 1] && !used[i - 1]) continue;
                used[i] = true;
                path.push_back(nums[i]);
                dfs();
                path.pop_back();
                used[i] = false;
            }
        };

        dfs();
        return ans;
    }
};
// 时间 O(n × n!)，空间 O(n)（递归栈 + used，不计输出）""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记先排序：不排序则 <code>nums[i]==nums[i-1]</code> 剪枝无效，仍会输出重复排列。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 同层去重条件写反：应是 <code>not used[i-1]</code>（左边相同值未用才跳过），写成 <code>used[i-1]</code> 会误剪合法分支、漏解。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 收集答案时必须存 <code>path[:]</code> 副本；回溯后忘记 <code>pop</code> 或恢复 <code>used[i]</code> 会导致脏状态。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：全相同</div>
    <code>nums = [1,1,1] → [[1,1,1]]</code>（只有一种排列）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：两两重复</div>
    <code>nums = [1,1,2,2] → 6 种不重复排列</code>（4!/(2!×2!) = 6）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：无重复</div>
    <code>nums = [1,2,3] → 6 种排列</code>（退化为 #46，剪枝条件不触发）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：单元素</div>
    <code>nums = [0] → [[0]]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：含负数</div>
    <code>nums = [-1,-1,0] → [[-1,-1,0],[-1,0,-1],[0,-1,-1]]</code>（排序后去重逻辑不变）
</div>""",
    },

    "rotate-image": {
        "type": "矩阵操作",
        "difficulty": "中等",
        "frontend_id": "48",
        "title": "旋转图像",
        "time_complexity": "O(n²)",
        "space_complexity": "O(1)（原地修改，不计输入）",
        "description": """<p>给定一个 <em>n</em> × <em>n</em> 的二维矩阵 <code>matrix</code> 表示一个图像。请你将图像<strong>顺时针旋转 90 度</strong>。</p>
<p>你必须在<strong><a href="https://baike.baidu.com/item/%E5%8E%9F%E5%9C%B0%E7%AE%97%E6%B3%95" target="_blank">原地</a></strong>旋转图像，这意味着你需要直接修改输入的二维矩阵。<strong>请不要</strong>使用另一个矩阵来旋转图像。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：matrix = [[1,2,3],[4,5,6],[7,8,9]]</div>
    <div class="example-output">输出：[[7,4,1],[8,5,2],[9,6,3]]</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：matrix = [[5,1,9,11],[2,4,8,10],[13,3,6,7],[15,14,12,16]]</div>
    <div class="example-output">输出：[[15,13,2,5],[14,3,4,1],[12,6,8,9],[16,7,10,11]]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>matrix</code></td><td>list&lt;list&lt;int&gt;&gt;</td><td><b>定义</b>：<code>n×n</code> 方阵，既是输入也是最终输出<br><b>维护</b>：分两步原地变换——先沿主对角线转置，再对每一行左右翻转<br><b>更新</b>：转置交换 <code>matrix[i][j]</code> 与 <code>matrix[j][i]</code>；翻转交换行内 <code>matrix[i][left]</code> 与 <code>matrix[i][right]</code></td></tr>
    <tr><td><code>n</code></td><td>int</td><td><b>定义</b>：矩阵边长，<code>n = len(matrix)</code><br><b>维护</b>：转置时 <code>i</code> 取 <code>0..n-1</code>，<code>j</code> 取 <code>i+1..n-1</code>，避免同一对元素交换两次<br><b>更新</b>：全程不变，控制两层循环边界</td></tr>
    <tr><td><code>i, j</code></td><td>int</td><td><b>定义</b>：转置阶段的双重下标，遍历上三角区域<br><b>维护</b>：每对 <code>(i,j)</code> 满足 <code>j &gt; i</code>，交换 <code>matrix[i][j]</code> 与 <code>matrix[j][i]</code><br><b>更新</b>：双重循环递增；转置完成后进入逐行翻转阶段</td></tr>
    <tr><td><code>left, right</code></td><td>int</td><td><b>定义</b>：翻转第 <code>i</code> 行时的双指针，分别指向行首与行尾<br><b>维护</b>：<code>left &lt; right</code> 时交换 <code>matrix[i][left]</code> 与 <code>matrix[i][right]</code>，然后 <code>left++</code>、<code>right--</code><br><b>更新</b>：相遇时当前行翻转完成，换下一行</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：开一个新 <code>n×n</code> 数组，按公式 <code>new[j][n-1-i] = old[i][j]</code> 填值——思路正确，但题目要求原地，额外 <code>O(n²)</code> 空间会被判不符合。</p>
<p class="thinking-step">2. 重复在哪里？若逐元素搬到临时变量再写回，本质上仍需要辅助存储；要把「顺时针 90°」拆成可在原数组上完成的原子操作。</p>
<p class="thinking-step">3. 关键观察：顺时针 90° = 先<strong>转置</strong>（沿主对角线交换）再对<strong>每一行左右翻转</strong>。手画 3×3 例子可验证：转置后 [[1,4,7],[2,5,8],[3,6,9]]，逐行翻转即得目标。</p>
<p class="thinking-step">4. 坐标规律：原位置 <code>(i,j)</code> 顺时针 90° 后到 <code>(j, n-1-i)</code>；转置把 <code>(i,j)→(j,i)</code>，行翻转把 <code>(j,i)→(j, n-1-i)</code>，两步合成即目标映射。</p>
<p class="thinking-step">5. 另一种等价写法是按「同心层」四元组循环交换（每次转 4 个角），但转置+翻转代码更短、不易写错下标；<code>n ≤ 20</code>，<code>O(n²)</code> 完全够用。</p>""",
        "code_steps": """<p class="code-step">1. 取 <code>n = len(matrix)</code></p>
<p class="code-step">2. <strong>转置</strong>：双重循环 <code>for i in range(n): for j in range(i+1, n):</code> 交换 <code>matrix[i][j]</code> 与 <code>matrix[j][i]</code></p>
<p class="code-step">3. <strong>逐行翻转</strong>：对每行 <code>i</code>，令 <code>left=0, right=n-1</code>，当 <code>left &lt; right</code> 时交换两端元素并收缩指针</p>
<p class="code-step">4. 两步完成后 <code>matrix</code> 即为顺时针 90° 结果，无需返回值（原地修改）</p>""",
        "code_python": """class Solution:
    def rotate(self, matrix: List[List[int]]) -> None:
        n = len(matrix)
        # 1. 沿主对角线转置
        for i in range(n):
            for j in range(i + 1, n):
                matrix[i][j], matrix[j][i] = matrix[j][i], matrix[i][j]
        # 2. 每一行左右翻转
        for i in range(n):
            left, right = 0, n - 1
            while left < right:
                matrix[i][left], matrix[i][right] = matrix[i][right], matrix[i][left]
                left += 1
                right -= 1""",
        "code_cpp": """class Solution {
public:
    void rotate(vector<vector<int>>& matrix) {
        int n = matrix.size();
        // 1. 沿主对角线转置
        for (int i = 0; i < n; i++) {
            for (int j = i + 1; j < n; j++) {
                swap(matrix[i][j], matrix[j][i]);
            }
        }
        // 2. 每一行左右翻转
        for (int i = 0; i < n; i++) {
            int left = 0, right = n - 1;
            while (left < right) {
                swap(matrix[i][left], matrix[i][right]);
                left++;
                right--;
            }
        }
    }
};
// 时间 O(n²)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 转置时 <code>j</code> 必须从 <code>i+1</code> 开始，不能从 0 开始——否则同一对元素会被交换两次，等于没转置。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 逆时针 90° 是「转置 + 逐列翻转」或「先逐行翻转再转置」，与顺时针步骤不同；混用会得到错误结果。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 题目要求原地修改、无返回值；新建矩阵再赋值虽能 AC 部分测试，但不符合题意且浪费空间。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：1×1 矩阵</div>
    <code>matrix = [[1]] → [[1]]</code>（转置与翻转均为空操作）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：2×2 矩阵</div>
    <code>matrix = [[1,2],[3,4]] → [[3,1],[4,2]]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：含负数</div>
    <code>matrix = [[-1,2],[-3,4]] → [[-3,-1],[4,2]]</code>（符号不影响交换逻辑）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：奇数边长 3×3</div>
    <code>matrix = [[1,2,3],[4,5,6],[7,8,9]] → [[7,4,1],[8,5,2],[9,6,3]]</code>（中心元素 5 转置后仍在中心）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：偶数边长 4×4</div>
    <code>见示例 2</code>（无单独中心格，全靠成对交换完成）
</div>""",
    },
    "group-anagrams": {
        "type": "哈希表",
        "difficulty": "中等",
        "frontend_id": "49",
        "title": "字母异位词分组",
        "time_complexity": "O(n · k log k)",
        "space_complexity": "O(n · k)",
        "description": """<p>给你一个字符串数组，请你将 <strong>字母异位词</strong> 组合在一起。可以按任意顺序返回结果列表。</p>
<p><strong>字母异位词</strong> 是由重新排列源单词的所有字母得到的一个新单词。通常，所有源单词中的字母恰好只使用一次。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：strs = ["eat","tea","tan","ate","nat","bat"]</div>
    <div class="example-output">输出：[["bat"],["nat","tan"],["ate","eat","tea"]]</div>
    <div class="example-explain"><code>"nat"</code> 与 <code>"tan"</code> 互为异位词；<code>"ate"</code>、<code>"eat"</code>、<code>"tea"</code> 互为异位词；<code>"bat"</code> 单独成组。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：strs = [""]</div>
    <div class="example-output">输出：[[""]]</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：strs = ["a"]</div>
    <div class="example-output">输出：[["a"]]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>groups</code></td><td>dict[str, list[str]]</td><td><b>定义</b>：从「异位词签名」到「同组字符串列表」的哈希表，最终答案即其所有 value<br><b>维护</b>：遍历过程中，同一签名下的字符串始终被放在同一个列表里<br><b>更新</b>：每处理一个 <code>s</code>，计算签名 <code>key</code>，执行 <code>groups.setdefault(key, []).append(s)</code></td></tr>
    <tr><td><code>s</code></td><td>str</td><td><b>定义</b>：当前正在处理的输入字符串<br><b>维护</b>：外层循环每次取 <code>strs</code> 中的一个元素，内层只读不改原串<br><b>更新</b>：按输入顺序逐个推进，直到全部处理完</td></tr>
    <tr><td><code>key</code></td><td>str</td><td><b>定义</b>：字符串 <code>s</code> 的异位词签名，取排序后的结果（如 <code>"eat" → "aet"</code>）<br><b>维护</b>：互为异位词的字符串必然得到相同的 <code>key</code>，不同组则 <code>key</code> 不同<br><b>更新</b>：对每个 <code>s</code> 重新计算：<code>key = "".join(sorted(s))</code></td></tr>
    <tr><td><code>strs</code></td><td>list[str]</td><td><b>定义</b>：输入字符串数组，长度 <code>n</code>，每个串长度不超过 100<br><b>维护</b>：只读遍历，不修改元素内容<br><b>更新</b>：作为外层循环的数据源，驱动整次分组</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：对每个字符串，和其余所有串两两比较是否为异位词（排序后相等或字符频次相同），相同则划入同一组——思路正确，但最坏要 O(n²) 次比较，每次比较还要 O(k log k) 排序。</p>
<p class="thinking-step">2. 重复在哪里？判断「eat 和 tea 是否同组」时，其实不必关心它们具体怎么排列，只关心<strong>字母 multiset 是否相同</strong>——也就是说，异位词共享同一个「签名」。</p>
<p class="thinking-step">3. 关键转化：为每个字符串算一个签名 <code>key</code>（排序后的串，如 <code>"tan" → "ant"</code>），用哈希表 <code>groups[key]</code> 收集所有同签名字符串；扫一遍输入即可完成分组。</p>
<p class="thinking-step">4. 手推示例 1：<code>"eat","tea","ate"</code> 的 key 都是 <code>"aet"</code>，落入同一列表；<code>"tan","nat"</code> 的 key 都是 <code>"ant"</code>；<code>"bat"</code> 的 key 是 <code>"abt"</code>，单独一组。</p>
<p class="thinking-step">5. 另一种等价签名是长度 26 的字符计数元组（O(k) 不需排序），但排序写法更短；<code>n ≤ 10⁴, k ≤ 100</code>，总复杂度 O(n · k log k) 完全够用。</p>""",
        "code_steps": """<p class="code-step">1. 初始化空哈希表 <code>groups = {}</code></p>
<p class="code-step">2. 遍历每个字符串 <code>s in strs</code></p>
<p class="code-step">3. 计算签名 <code>key = "".join(sorted(s))</code></p>
<p class="code-step">4. 若 <code>key</code> 不在表中则 <code>groups[key] = []</code>，然后将 <code>s</code> 追加到 <code>groups[key]</code></p>
<p class="code-step">5. 返回 <code>list(groups.values())</code>（外层列表顺序任意）</p>""",
        "code_python": """class Solution:
    def groupAnagrams(self, strs: List[str]) -> List[List[str]]:
        groups: dict[str, list[str]] = {}
        for s in strs:
            key = "".join(sorted(s))
            if key not in groups:
                groups[key] = []
            groups[key].append(s)
        return list(groups.values())""",
        "code_cpp": """class Solution {
public:
    vector<vector<string>> groupAnagrams(vector<string>& strs) {
        unordered_map<string, vector<string>> groups;
        for (const string& s : strs) {
            string key = s;
            sort(key.begin(), key.end());
            groups[key].push_back(s);
        }
        vector<vector<string>> ans;
        for (auto& [k, v] : groups) {
            ans.push_back(move(v));
        }
        return ans;
    }
};
// 时间 O(n·k log k)，空间 O(n·k)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 不能用「字符串长度」当 key——<code>"ab"</code> 和 <code>"cd"</code> 长度相同但不是异位词，必须比较字母组成（排序或计数）。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 返回的是「分组列表的列表」，外层顺序任意，但每组内的字符串必须来自输入、不能遗漏或重复。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 空字符串 <code>""</code> 排序后仍是 <code>""</code>，应正常入组；不要当作特殊值跳过。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单个字符串</div>
    <code>strs = ["a"] → [["a"]]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：空字符串</div>
    <code>strs = [""] → [[""]]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：全部互为异位词</div>
    <code>strs = ["abc","bca","cab"] → [["abc","bca","cab"]]</code>（只有一个分组）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：全部不同组</div>
    <code>strs = ["a","b","c"] → [["a"],["b"],["c"]]</code>（每组仅一个元素）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：相同字符串重复出现</div>
        <code>strs = ["dd","dd"] → [["dd","dd"]]</code>（相同签名，应归入同一组）
</div>""",
    },

    "powx-n": {
        "type": "数学模拟",
        "difficulty": "中等",
        "frontend_id": "50",
        "title": "Pow(x, n)",
        "time_complexity": "O(log|n|)",
        "space_complexity": "O(1)",
        "description": """<p>实现 <a href="https://www.cplusplus.com/reference/valarray/pow/" target="_blank">pow(<em>x</em>, <em>n</em>)</a>，即计算 <code>x</code> 的整数 <code>n</code> 次幂函数（即，<code>x<sup>n</sup></code>）。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：x = 2.00000, n = 10</div>
    <div class="example-output">输出：1024.00000</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：x = 2.10000, n = 3</div>
    <div class="example-output">输出：9.26100</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：x = 2.00000, n = -2</div>
    <div class="example-output">输出：0.25000</div>
    <div class="example-explain"><code>2<sup>-2</sup> = 1/2<sup>2</sup> = 1/4 = 0.25</code></div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>result</code></td><td>double</td><td><b>定义</b>：当前已累积的幂次结果，初始为 1.0<br><b>维护</b>：每当指数 <code>exp</code> 的最低二进制位为 1 时，乘上当前的底数 <code>x</code><br><b>更新</b>：若 <code>exp &amp; 1</code> 则 <code>result *= x</code>；每轮循环结束后 <code>x</code> 会自乘，<code>exp</code> 右移一位</td></tr>
    <tr><td><code>x</code></td><td>double</td><td><b>定义</b>：当前轮的「底数」，代表 <code>原底数<sup>2<sup>k</sup></sup></code>（k 为已右移的位数）<br><b>维护</b>：每轮循环末尾自乘一次，相当于底数平方<br><b>更新</b>：若 <code>n &lt; 0</code> 先变为 <code>1/x</code>；循环中 <code>x *= x</code></td></tr>
    <tr><td><code>exp</code></td><td>long long</td><td><b>定义</b>：剩余待处理的指数（绝对值），用 long long 避免 <code>INT_MIN</code> 取负溢出<br><b>维护</b>：每轮右移一位，等价于将指数二进制表示从低位向高位消费<br><b>更新</b>：若原 <code>n &lt; 0</code> 则 <code>exp = -(long long)n</code>；否则 <code>exp = n</code>；循环中 <code>exp &gt;&gt;= 1</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：循环 <code>n</code> 次做 <code>result *= x</code>——思路对，但 <code>n</code> 可达 2³¹，O(n) 必超时。</p>
<p class="thinking-step">2. 重复在哪里？乘方满足 <code>x<sup>n</sup> = x<sup>n/2</sup> × x<sup>n/2</sup></code>（n 为偶数）或 <code>x<sup>n</sup> = x × x<sup>n-1</sup></code>（n 为奇数）——同一底数被反复平方，可以「折半」处理指数。</p>
<p class="thinking-step">3. 关键转化（快速幂）：把 <code>n</code> 写成二进制，例如 <code>10 = 1010₂</code>，则 <code>x<sup>10</sup> = x<sup>8</sup> × x<sup>2</sup>。从低位到高位扫描：当前位为 1 就把 <code>result</code> 乘上此时的 <code>x</code>，然后 <code>x</code> 自乘、<code>n</code> 右移一位。</p>
<p class="thinking-step">4. 手推示例 1（x=2, n=10）：<code>10 = 1010₂</code>。第 1 轮（末位 0）只平方 x→4；第 2 轮（末位 1）result×4=4，x→16；第 3 轮（末位 0）x→256；第 4 轮（末位 1）result×256=1024。✓</p>
<p class="thinking-step">5. 负指数：若 <code>n &lt; 0</code>，等价于计算 <code>(1/x)<sup>|n|</sup></code>，先把 <code>x</code> 取倒数、<code>exp</code> 取绝对值；<code>n = INT_MIN</code> 时 <code>-n</code> 在 32 位会溢出，必须用 <code>long long</code> 存指数。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>n &lt; 0</code>：令 <code>x = 1.0 / x</code>，<code>exp = -(long long)n</code>；否则 <code>exp = n</code></p>
<p class="code-step">2. 初始化 <code>result = 1.0</code></p>
<p class="code-step">3. 循环 <code>while exp &gt; 0</code>：若 <code>exp &amp; 1</code>（最低位为 1），则 <code>result *= x</code></p>
<p class="code-step">4. 每轮末尾：<code>x *= x</code>（底数平方），<code>exp &gt;&gt;= 1</code>（指数折半）</p>
<p class="code-step">5. 返回 <code>result</code></p>""",
        "code_python": """class Solution:
    def myPow(self, x: float, n: int) -> float:
        exp = n
        if exp < 0:
            x = 1.0 / x
            exp = -exp          # Python int 无溢出，INT_MIN 也安全
        result = 1.0
        while exp:
            if exp & 1:         # 当前二进制位为 1，乘上这一轮的底数
                result *= x
            x *= x              # 底数平方，对应指数左移一位
            exp >>= 1
        return result""",
        "code_cpp": """class Solution {
public:
    double myPow(double x, int n) {
        long long exp = n;          // 用 long long 避免 INT_MIN 取负溢出
        if (exp < 0) {
            x = 1.0 / x;
            exp = -exp;
        }
        double result = 1.0;
        while (exp > 0) {
            if (exp & 1)            // 当前二进制位为 1
                result *= x;
            x *= x;                 // 底数平方
            exp >>= 1;
        }
        return result;
    }
};
// 时间 O(log|n|)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> <code>n = INT_MIN (-2147483648)</code> 时，<code>-n</code> 在 32 位 int 中会溢出；C++ 必须先把 <code>n</code> 转成 <code>long long</code> 再取负。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 负指数要先对 <code>x</code> 取倒数再算正指数幂，不要直接循环负数次乘法。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 判断当前位用 <code>exp &amp; 1</code> 或 <code>exp % 2 == 1</code>，不要用浮点；底数 <code>x</code> 可以为 0（此时 <code>n &gt; 0</code> 才出现，结果为 0）。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：指数为 0</div>
    <code>x = 2.0, n = 0 → 1.0</code>（任何非零数的 0 次幂为 1）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：负指数</div>
    <code>x = 2.0, n = -2 → 0.25</code>（等价于 1/4）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：底数为 1</div>
    <code>x = 1.0, n = 100000 → 1.0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：INT_MIN 指数</div>
    <code>x = 2.0, n = -2147483648 → 2.0<sup>-2147483648</sup></code>（需 long long 处理，不能对 int 直接取负）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：底数为负、指数为偶数</div>
    <code>x = -2.0, n = 2 → 4.0</code>（负底数偶次幂为正）
</div>""",
    },

    "n-queens": {
        "type": "回溯",
        "difficulty": "困难",
        "frontend_id": "51",
        "title": "N 皇后",
        "time_complexity": "O(n!)（剪枝后远好于 n^n 全枚举）",
        "space_complexity": "O(n)（递归栈 + 冲突集合，不计输出）",
        "description": """<p>按照国际象棋的规则，皇后可以攻击与之处在同一行或同一列或同一斜线上的棋子。</p>
<p><strong>n 皇后问题</strong> 研究的是如何将 <code>n</code> 个皇后放置在 <code>n×n</code> 的棋盘上，并且使皇后彼此之间不能相互攻击。</p>
<p>给你一个整数 <code>n</code>，返回所有不同的 <strong>n 皇后问题</strong> 的解决方案。</p>
<p>每一种解法包含一个不同的 <strong>n 皇后问题</strong> 的棋子放置方案，该方案中 <code>'Q'</code> 和 <code>'.'</code> 分别代表了皇后和空位。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：n = 4</div>
    <div class="example-output">输出：[[".Q..","...Q","Q...","..Q."],["..Q.","Q...","...Q",".Q.."]]</div>
    <div class="example-explain">4 皇后问题存在两个不同的解法，如上图所示（同一行、列、斜线不能有两个皇后）。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：n = 1</div>
    <div class="example-output">输出：[["Q"]]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>queens</code></td><td>int[n]</td><td><b>定义</b>：<code>queens[row]</code> 表示第 <code>row</code> 行皇后所在的列号<br><b>维护</b>：每行恰好放一个皇后，用一维数组即可完整描述当前部分解<br><b>更新</b>：在 <code>row</code> 行尝试列 <code>col</code> 时令 <code>queens[row]=col</code>；回溯返回后该位置会被下一列覆盖</td></tr>
    <tr><td><code>cols</code></td><td>set&lt;int&gt;</td><td><b>定义</b>：已被占用的列号集合<br><b>维护</b>：任意时刻，已放置的皇后两两不同列<br><b>更新</b>：在 <code>(row,col)</code> 放皇后前查 <code>col not in cols</code>；放入时 <code>add(col)</code>，回溯时 <code>remove(col)</code></td></tr>
    <tr><td><code>diag1</code></td><td>set&lt;int&gt;</td><td><b>定义</b>：主对角线标识 <code>row - col</code> 的已占用集合（↘ 方向同线相等）<br><b>维护</b>：同一主对角线上任意两格 <code>row-col</code> 相同<br><b>更新</b>：放皇后前查 <code>(row-col) not in diag1</code>；放入/撤销与 <code>cols</code> 同步</td></tr>
    <tr><td><code>diag2</code></td><td>set&lt;int&gt;</td><td><b>定义</b>：副对角线标识 <code>row + col</code> 的已占用集合（↗ 方向同线相等）<br><b>维护</b>：同一副对角线上任意两格 <code>row+col</code> 相同<br><b>更新</b>：放皇后前查 <code>(row+col) not in diag2</code>；放入/撤销与 <code>cols</code> 同步</td></tr>
    <tr><td><code>row</code></td><td>int</td><td><b>定义</b>：当前待放置皇后的行号（从 0 到 n-1）<br><b>维护</b>：DFS 逐行向下推进，每行只尝试合法列<br><b>更新</b>：初始为 0；每成功放一行后 <code>row+1</code> 递归；<code>row==n</code> 时收集完整解</td></tr>
    <tr><td><code>ans</code></td><td>list&lt;list&lt;str&gt;&gt;</td><td><b>定义</b>：所有合法棋盘的字符串表示<br><b>维护</b>：仅当 <code>row==n</code> 时，按 <code>queens</code> 构造 n 行字符串并加入<br><b>更新</b>：每到达叶子层追加一次；构造时第 <code>r</code> 行在 <code>queens[r]</code> 处放 <code>'Q'</code>，其余为 <code>'.'</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：在 <code>n×n</code> 的每个格子里决定放或不放皇后，共 <code>2^{n²}</code> 种状态，再过滤出恰好 n 个皇后且互不攻击的——思路对，但状态空间巨大。</p>
<p class="thinking-step">2. 第一个剪枝：每行必须恰好一个皇后（否则某行空着或有两个，都不合法），问题变成「为每一行选一个列」，至多 <code>n^n</code> 种排列。</p>
<p class="thinking-step">3. 重复在哪里？按行放置时，子问题变成「前 <code>row</code> 行已放好，第 <code>row</code> 行该放哪一列？」——很多列选法会与已有皇后同列或同斜线冲突，却还要把后面所有行试完。</p>
<p class="thinking-step">4. 关键转化：用 <code>cols</code>、<code>diag1(row-col)</code>、<code>diag2(row+col)</code> 三个集合 O(1) 判断冲突；DFS 逐行枚举列，能放就递归下一行，子树走不通立刻撤销换列。</p>
<p class="thinking-step">5. 手推 n=4：第 0 行试 col=0 会一路走到死路；col=1 得解 <code>".Q.."/"...Q"/"Q..."/"..Q."</code>；继续搜索还能找到对称解。<code>n≤9</code>，回溯深度 ≤ 9，完全可行。</p>""",
        "code_steps": """<p class="code-step">1. 初始化 <code>ans = []</code>、<code>queens = [0]*n</code>，以及空集合 <code>cols, diag1, diag2</code></p>
<p class="code-step">2. 定义 DFS <code>backtrack(row)</code>：若 <code>row == n</code>，按 <code>queens</code> 构造 n 行字符串加入 <code>ans</code> 并返回</p>
<p class="code-step">3. 对 <code>col</code> 从 0 到 n-1：若 <code>col in cols</code> 或 <code>(row-col) in diag1</code> 或 <code>(row+col) in diag2</code>，跳过</p>
<p class="code-step">4. 否则：登记三个集合、<code>queens[row]=col</code>，递归 <code>backtrack(row+1)</code></p>
<p class="code-step">5. 回溯：从三个集合中移除本次登记，继续尝试下一列</p>
<p class="code-step">6. 从 <code>backtrack(0)</code> 启动，返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def solveNQueens(self, n: int) -> List[List[str]]:
        ans: list[list[str]] = []
        queens = [0] * n
        cols: set[int] = set()
        diag1: set[int] = set()   # row - col
        diag2: set[int] = set()   # row + col

        def backtrack(row: int) -> None:
            if row == n:
                board = []
                for r in range(n):
                    line = ['.'] * n
                    line[queens[r]] = 'Q'
                    board.append(''.join(line))
                ans.append(board)
                return
            for col in range(n):
                if col in cols or (row - col) in diag1 or (row + col) in diag2:
                    continue
                cols.add(col)
                diag1.add(row - col)
                diag2.add(row + col)
                queens[row] = col
                backtrack(row + 1)
                cols.remove(col)
                diag1.remove(row - col)
                diag2.remove(row + col)

        backtrack(0)
        return ans""",
        "code_cpp": """class Solution {
public:
    vector<vector<string>> solveNQueens(int n) {
        vector<vector<string>> ans;
        vector<int> queens(n, 0);
        unordered_set<int> cols, diag1, diag2;

        function<void(int)> backtrack = [&](int row) {
            if (row == n) {
                vector<string> board(n, string(n, '.'));
                for (int r = 0; r < n; ++r)
                    board[r][queens[r]] = 'Q';
                ans.push_back(move(board));
                return;
            }
            for (int col = 0; col < n; ++col) {
                if (cols.count(col) || diag1.count(row - col) || diag2.count(row + col))
                    continue;
                cols.insert(col);
                diag1.insert(row - col);
                diag2.insert(row + col);
                queens[row] = col;
                backtrack(row + 1);
                cols.erase(col);
                diag1.erase(row - col);
                diag2.erase(row + col);
            }
        };

        backtrack(0);
        return ans;
    }
};
// 时间 O(n!)，空间 O(n)（递归栈 + 集合，不计输出）""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 回溯不撤销：放入皇后后递归返回，必须从 <code>cols/diag1/diag2</code> 中移除本次登记，否则污染兄弟分支。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 斜线判断写错：主对角线是 <code>row - col</code> 相同，副对角线是 <code>row + col</code> 相同；不要混用或漏判其中一种。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 输出格式：每行是长度为 n 的字符串，<code>'Q'</code> 与 <code>'.'</code> 组成；不是坐标列表，也不是二维字符数组的嵌套列表混用 int。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：n = 1</div>
    <code>n = 1 → [["Q"]]</code>（唯一一格放皇后）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：n = 2 或 3 无解</div>
    <code>n = 2 → []，n = 3 → []</code>（小棋盘不存在合法放置，应返回空列表）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：n = 4 两解</div>
    <code>n = 4 → 2 种棋盘</code>（经典样例，注意两种解互为镜像/旋转）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：n = 9 边界</div>
    <code>n = 9</code>（题目上限，回溯深度 9，需依赖剪枝）
</div>""",
    },
    "n-queens-ii": {
        "type": "回溯",
        "difficulty": "困难",
        "frontend_id": "52",
        "title": "N 皇后 II",
        "time_complexity": "O(n!)（剪枝后远好于 n^n 全枚举）",
        "space_complexity": "O(n)（递归栈 + 冲突集合）",
        "description": """<p><strong>n 皇后问题</strong> 研究的是如何将 <code>n</code> 个皇后放置在 <code>n×n</code> 的棋盘上，并且使皇后彼此之间不能相互攻击。</p>
<p>给你一个整数 <code>n</code>，返回 <strong>n 皇后问题</strong> 不同的解决方案的数量。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：n = 4</div>
    <div class="example-output">输出：2</div>
    <div class="example-explain">4 皇后问题存在两个不同的解法，如上图所示（同一行、列、斜线不能有两个皇后）。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：n = 1</div>
    <div class="example-output">输出：1</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>queens</code></td><td>int[n]</td><td><b>定义</b>：<code>queens[row]</code> 表示第 <code>row</code> 行皇后所在的列号<br><b>维护</b>：每行恰好放一个皇后，一维数组即可描述当前部分解<br><b>更新</b>：在 <code>row</code> 行尝试列 <code>col</code> 时令 <code>queens[row]=col</code>；回溯返回后该位置会被下一列覆盖</td></tr>
    <tr><td><code>cols</code></td><td>set&lt;int&gt;</td><td><b>定义</b>：已被占用的列号集合<br><b>维护</b>：任意时刻，已放置的皇后两两不同列<br><b>更新</b>：在 <code>(row,col)</code> 放皇后前查 <code>col not in cols</code>；放入时 <code>add(col)</code>，回溯时 <code>remove(col)</code></td></tr>
    <tr><td><code>diag1</code></td><td>set&lt;int&gt;</td><td><b>定义</b>：主对角线标识 <code>row - col</code> 的已占用集合（↘ 方向同线相等）<br><b>维护</b>：同一主对角线上任意两格 <code>row-col</code> 相同<br><b>更新</b>：放皇后前查 <code>(row-col) not in diag1</code>；放入/撤销与 <code>cols</code> 同步</td></tr>
    <tr><td><code>diag2</code></td><td>set&lt;int&gt;</td><td><b>定义</b>：副对角线标识 <code>row + col</code> 的已占用集合（↗ 方向同线相等）<br><b>维护</b>：同一副对角线上任意两格 <code>row+col</code> 相同<br><b>更新</b>：放皇后前查 <code>(row+col) not in diag2</code>；放入/撤销与 <code>cols</code> 同步</td></tr>
    <tr><td><code>row</code></td><td>int</td><td><b>定义</b>：当前待放置皇后的行号（从 0 到 n-1）<br><b>维护</b>：DFS 逐行向下推进，每行只尝试合法列<br><b>更新</b>：初始为 0；每成功放一行后 <code>row+1</code> 递归；<code>row==n</code> 时说明找到一种完整解</td></tr>
    <tr><td><code>count</code></td><td>int</td><td><b>定义</b>：合法完整解的总数<br><b>维护</b>：仅当 <code>row==n</code> 时加 1，无需构造棋盘字符串<br><b>更新</b>：每到达叶子层 <code>count += 1</code>；DFS 结束后返回 <code>count</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：在 <code>n×n</code> 的每个格子里决定放或不放皇后，共 <code>2^{n²}</code> 种状态，再过滤出恰好 n 个皇后且互不攻击的——思路对，但状态空间巨大。</p>
<p class="thinking-step">2. 第一个剪枝：每行必须恰好一个皇后，问题变成「为每一行选一个列」，至多 <code>n^n</code> 种排列。</p>
<p class="thinking-step">3. 重复在哪里？按行放置时，很多列选法与已有皇后同列或同斜线冲突，却还要把后面所有行试完——和 #51 N 皇后完全相同的搜索树，只是本题不要求输出棋盘。</p>
<p class="thinking-step">4. 关键转化：用 <code>cols</code>、<code>diag1(row-col)</code>、<code>diag2(row+col)</code> 三个集合 O(1) 判断冲突；DFS 逐行枚举列，能放就递归下一行，<code>row==n</code> 时 <code>count+=1</code> 即可，不必构造字符串棋盘。</p>
<p class="thinking-step">5. 手推 n=4：搜索过程与 #51 一致，最终数到 2 种合法放置；<code>n=2/3</code> 时 <code>count=0</code>。<code>n≤9</code>，回溯深度 ≤ 9，完全可行。</p>""",
        "code_steps": """<p class="code-step">1. 初始化 <code>count = 0</code>、<code>queens = [0]*n</code>，以及空集合 <code>cols, diag1, diag2</code></p>
<p class="code-step">2. 定义 DFS <code>backtrack(row)</code>：若 <code>row == n</code>，<code>count += 1</code> 并返回</p>
<p class="code-step">3. 对 <code>col</code> 从 0 到 n-1：若 <code>col in cols</code> 或 <code>(row-col) in diag1</code> 或 <code>(row+col) in diag2</code>，跳过</p>
<p class="code-step">4. 否则：登记三个集合、<code>queens[row]=col</code>，递归 <code>backtrack(row+1)</code></p>
<p class="code-step">5. 回溯：从三个集合中移除本次登记，继续尝试下一列</p>
<p class="code-step">6. 从 <code>backtrack(0)</code> 启动，返回 <code>count</code></p>""",
        "code_python": """class Solution:
    def totalNQueens(self, n: int) -> int:
        count = 0
        queens = [0] * n
        cols: set[int] = set()
        diag1: set[int] = set()   # row - col
        diag2: set[int] = set()   # row + col

        def backtrack(row: int) -> None:
            nonlocal count
            if row == n:
                count += 1
                return
            for col in range(n):
                if col in cols or (row - col) in diag1 or (row + col) in diag2:
                    continue
                cols.add(col)
                diag1.add(row - col)
                diag2.add(row + col)
                queens[row] = col
                backtrack(row + 1)
                cols.remove(col)
                diag1.remove(row - col)
                diag2.remove(row + col)

        backtrack(0)
        return count""",
        "code_cpp": """class Solution {
public:
    int totalNQueens(int n) {
        int count = 0;
        vector<int> queens(n, 0);
        unordered_set<int> cols, diag1, diag2;

        function<void(int)> backtrack = [&](int row) {
            if (row == n) {
                ++count;
                return;
            }
            for (int col = 0; col < n; ++col) {
                if (cols.count(col) || diag1.count(row - col) || diag2.count(row + col))
                    continue;
                cols.insert(col);
                diag1.insert(row - col);
                diag2.insert(row + col);
                queens[row] = col;
                backtrack(row + 1);
                cols.erase(col);
                diag1.erase(row - col);
                diag2.erase(row + col);
            }
        };

        backtrack(0);
        return count;
    }
};
// 时间 O(n!)，空间 O(n)（递归栈 + 集合）""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 回溯不撤销：放入皇后后递归返回，必须从 <code>cols/diag1/diag2</code> 中移除本次登记，否则污染兄弟分支、计数偏大。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 斜线判断写错：主对角线是 <code>row - col</code> 相同，副对角线是 <code>row + col</code> 相同；不要混用或漏判其中一种。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 本题只计数：到达 <code>row==n</code> 时 <code>count+=1</code> 即可，不要像 #51 那样构造棋盘字符串——多此一举且更慢。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：n = 1</div>
    <code>n = 1 → 1</code>（唯一一格放皇后，只有一种解）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：n = 2 或 3 无解</div>
    <code>n = 2 → 0，n = 3 → 0</code>（小棋盘不存在合法放置）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：n = 4 两解</div>
    <code>n = 4 → 2</code>（经典样例，与 #51 的解数一致）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：n = 9 边界</div>
    <code>n = 9</code>（题目上限，回溯深度 9，需依赖剪枝）
</div>""",
    },

    "maximum-subarray": {
        "type": "一维DP",
        "difficulty": "中等",
        "frontend_id": "53",
        "title": "最大子数组和",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>给你一个整数数组 <code>nums</code>，请你找出一个具有最大和的连续子数组（子数组最少包含一个元素），返回其最大和。</p>
<p><strong>子数组</strong> 是数组中的一个连续部分。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [-2,1,-3,4,-1,2,1,-5,4]</div>
    <div class="example-output">输出：6</div>
    <div class="example-explain">连续子数组 [4,-1,2,1] 的和最大，为 6。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [1]</div>
    <div class="example-output">输出：1</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：nums = [5,4,-1,7,8]</div>
    <div class="example-output">输出：23</div>
    <div class="example-explain">整个数组即为最大子数组，和为 23。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>cur</code></td><td>int</td><td><b>定义</b>：以当前下标 <code>i</code> <b>结尾</b> 的连续子数组的最大和<br><b>维护</b>：每扫到一个新元素，要么「接上前面的子数组」，要么「从当前元素重新开始」——取两者较大值<br><b>更新</b>：<code>cur = max(nums[i], cur + nums[i])</code>，即 Kadane 核心递推</td></tr>
    <tr><td><code>ans</code></td><td>int</td><td><b>定义</b>：遍历过程中见过的所有「以某位置结尾的子数组」中的全局最大和<br><b>维护</b>：每更新一次 <code>cur</code>，同步 <code>ans = max(ans, cur)</code><br><b>更新</b>：初始 <code>ans = nums[0]</code>（至少含一个元素），扫完返回 <code>ans</code></td></tr>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：从左到右扫描的下标，代表「当前考察的结尾位置」<br><b>维护</b>：<code>for i in range(1, n)</code>，第 0 个元素已用于初始化 <code>cur</code> 和 <code>ans</code><br><b>更新</b>：每轮用 <code>nums[i]</code> 更新 <code>cur</code>，再刷新 <code>ans</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：枚举所有连续子数组 <code>[l..r]</code>，对每个区间求和取最大，双重循环 O(n²)，<code>n=10⁵</code> 会超时。</p>
<p class="thinking-step">2. 重复在哪里？固定右端点 <code>r</code> 时，左端点 <code>l</code> 从 0 到 <code>r</code> 的区间和 <code>sum(l,r)</code> 可以从前一个 <code>sum(l,r-1)</code> 加上 <code>nums[r]</code> 得到——但更简单的是只关心「以 <code>r</code> 结尾」的最优子数组。</p>
<p class="thinking-step">3. 子问题定义：设 <code>dp[i]</code> = 以 <code>nums[i]</code> 结尾的连续子数组的最大和。则 <code>dp[i] = max(nums[i], dp[i-1] + nums[i])</code>——要么单独成段，要么接在前一段后面。</p>
<p class="thinking-step">4. 全局答案不在 <code>dp[n-1]</code>，而是 <code>max(dp[0..n-1])</code>：最优子数组可能结束在任意位置（如样例中结束在下标 6 而非末尾）。</p>
<p class="thinking-step">5. 手推 <code>[-2,1,-3,4,-1,2,1,-5,4]</code>：<code>cur</code> 依次为 -2→1→-2→4→3→5→6→1→5，<code>ans</code> 在扫到 6 时取到最大值 6，对应子数组 [4,-1,2,1]。</p>""",
        "code_steps": """<p class="code-step">1. 初始化 <code>cur = ans = nums[0]</code>（子数组至少含一个元素）</p>
<p class="code-step">2. 从下标 1 遍历到 <code>n-1</code></p>
<p class="code-step">3. 对每个 <code>nums[i]</code>：<code>cur = max(nums[i], cur + nums[i])</code>（接上 or 重启）</p>
<p class="code-step">4. 更新全局：<code>ans = max(ans, cur)</code></p>
<p class="code-step">5. 返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def maxSubArray(self, nums: List[int]) -> int:
        cur = ans = nums[0]
        for i in range(1, len(nums)):
            cur = max(nums[i], cur + nums[i])
            ans = max(ans, cur)
        return ans""",
        "code_cpp": """class Solution {
public:
    int maxSubArray(vector<int>& nums) {
        int cur = nums[0], ans = nums[0];
        for (int i = 1; i < nums.size(); i++) {
            cur = max(nums[i], cur + nums[i]);
            ans = max(ans, cur);
        }
        return ans;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 答案不是 <code>dp[n-1]</code>：最大子数组可以结束在任意位置，必须全程维护 <code>ans = max(ans, cur)</code>，不能只返回最后一次的 <code>cur</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 全负数数组：如 <code>[-3,-2,-1]</code>，<code>cur</code> 会不断被 <code>max(nums[i], ...)</code> 重置为当前元素，<code>ans</code> 应取最大的那个负数（-1），不能返回 0。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 初始化勿用 <code>cur=0</code>：子数组至少包含一个元素，应从 <code>nums[0]</code> 开始；若 <code>cur</code> 初值为 0，全正数组虽能蒙对，全负时会错成 0。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单元素</div>
    <code>nums = [1] → 1</code>（唯一子数组即自身）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：全负数</div>
    <code>nums = [-3, -2, -1] → -1</code>（必须选一个元素，取最大负数）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：全正数</div>
    <code>nums = [5, 4, -1, 7, 8] → 23</code>（整个数组即最优，无需截断）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：中间最优段</div>
    <code>nums = [-2, 1, -3, 4, -1, 2, 1, -5, 4] → 6</code>（最优子数组不贴首尾）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：前缀拖累</div>
    <code>nums = [-1, -2, 5, -1, 3] → 7</code>（前面负前缀应被丢弃，从 5 重启）
</div>""",
    },

    "spiral-matrix": {
        "type": "矩阵操作",
        "difficulty": "中等",
        "frontend_id": "54",
        "title": "螺旋矩阵",
        "time_complexity": "O(m × n)",
        "space_complexity": "O(1)（不计输出数组）",
        "description": """<p>给你一个 <code>m</code> 行 <code>n</code> 列的矩阵 <code>matrix</code>，请按照 <strong>顺时针螺旋顺序</strong>，返回矩阵中的所有元素。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：matrix = [[1,2,3],[4,5,6],[7,8,9]]</div>
    <div class="example-output">输出：[1,2,3,6,9,8,7,4,5]</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：matrix = [[1,2,3,4],[5,6,7,8],[9,10,11,12]]</div>
    <div class="example-output">输出：[1,2,3,4,8,12,11,10,9,5,6,7]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>ans</code></td><td>list&lt;int&gt;</td><td><b>定义</b>：按顺时针螺旋顺序收集到的所有元素<br><b>维护</b>：每走完一条边，就把该边上尚未访问的元素依次追加到 <code>ans</code><br><b>更新</b>：四条边（上→右→下→左）各扫一遍后，<code>ans</code> 长度增加当前「剩余矩形」的周长对应元素数</td></tr>
    <tr><td><code>top, bottom</code></td><td>int</td><td><b>定义</b>：当前待遍历子矩阵的上、下边界行号（含端点）<br><b>维护</b>：每完成一圈螺旋后，<code>top++</code>、<code>bottom--</code>，向内收缩一行<br><b>更新</b>：初始 <code>top=0, bottom=m-1</code>；当 <code>top &gt; bottom</code> 时纵向已无剩余行，停止</td></tr>
    <tr><td><code>left, right</code></td><td>int</td><td><b>定义</b>：当前待遍历子矩阵的左、右边界列号（含端点）<br><b>维护</b>：每完成一圈螺旋后，<code>left++</code>、<code>right--</code>，向内收缩一列<br><b>更新</b>：初始 <code>left=0, right=n-1</code>；当 <code>left &gt; right</code> 时横向已无剩余列，停止</td></tr>
    <tr><td><code>i, j</code></td><td>int</td><td><b>定义</b>：沿当前边扫描时的行、列下标<br><b>维护</b>：上边从左到右、右边从上到下、下边从右到左、左边从下到上，各用一层 <code>for</code> 推进<br><b>更新</b>：每访问 <code>matrix[i][j]</code> 后立即 <code>ans.append(...)</code>，避免重复访问</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：按螺旋路径手写坐标变化——从 <code>(0,0)</code> 出发，方向依次为右、下、左、上，遇边界或已访问格就转向；需要 <code>visited[m][n]</code> 防重复，时间 O(mn)，额外空间 O(mn)。</p>
<p class="thinking-step">2. 重复在哪里？方向数组解法每走一步都要判「是否出界 / 是否已访问」，逻辑分散在四个分支里，单行或单列时特别容易多走或漏走。</p>
<p class="thinking-step">3. 关键转化：把螺旋看成<strong>一圈圈剥洋葱</strong>——每一圈固定走四条边：顶行从左到右、右列从上到下、底行从右到左（若还有多行）、左列从下到上（若还有多列），然后四条边界各向内缩 1。</p>
<p class="thinking-step">4. 手推 3×3：第一圈收集 1,2,3 → 6,9 → 8,7 → 4；收缩后只剩中心 5，第二圈顶行单独收集 5，得到 [1,2,3,6,9,8,7,4,5]。</p>
<p class="thinking-step">5. 边界条件：底行仅在 <code>top &lt; bottom</code> 时遍历（避免与顶行重复）；左列仅在 <code>left &lt; right</code> 时遍历（避免与右列重复）。单行或单列矩阵靠这两条判断自然处理。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>matrix</code> 为空直接返回 <code>[]</code>；取 <code>m, n</code>，初始化 <code>top=0, bottom=m-1, left=0, right=n-1</code> 与空列表 <code>ans</code></p>
<p class="code-step">2. 当 <code>top &lt;= bottom</code> 且 <code>left &lt;= right</code> 时循环（当前还有未访问的子矩形）</p>
<p class="code-step">3. <strong>上边</strong>：<code>for j in range(left, right+1)</code>，收集 <code>matrix[top][j]</code></p>
<p class="code-step">4. <strong>右边</strong>：<code>for i in range(top+1, bottom+1)</code>，收集 <code>matrix[i][right]</code></p>
<p class="code-step">5. 若 <code>top &lt; bottom</code>，<strong>下边</strong>从 <code>right-1</code> 到 <code>left</code> 逆序收集 <code>matrix[bottom][j]</code></p>
<p class="code-step">6. 若 <code>left &lt; right</code>，<strong>左边</strong>从 <code>bottom-1</code> 到 <code>top+1</code> 逆序收集 <code>matrix[i][left]</code></p>
<p class="code-step">7. 收缩边界 <code>top++, bottom--, left++, right--</code>，进入下一圈</p>
<p class="code-step">8. 返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def spiralOrder(self, matrix: List[List[int]]) -> List[int]:
        if not matrix or not matrix[0]:
            return []
        m, n = len(matrix), len(matrix[0])
        top, bottom = 0, m - 1
        left, right = 0, n - 1
        ans: list[int] = []

        while top <= bottom and left <= right:
            # 上边：从左到右
            for j in range(left, right + 1):
                ans.append(matrix[top][j])
            # 右边：从上到下（跳过顶角，已在上边收集）
            for i in range(top + 1, bottom + 1):
                ans.append(matrix[i][right])
            # 下边：从右到左（仅当还有多行时）
            if top < bottom:
                for j in range(right - 1, left - 1, -1):
                    ans.append(matrix[bottom][j])
            # 左边：从下到上（仅当还有多列时）
            if left < right:
                for i in range(bottom - 1, top, -1):
                    ans.append(matrix[i][left])
            top += 1
            bottom -= 1
            left += 1
            right -= 1

        return ans""",
        "code_cpp": """class Solution {
public:
    vector<int> spiralOrder(vector<vector<int>>& matrix) {
        vector<int> ans;
        if (matrix.empty() || matrix[0].empty()) return ans;
        int m = matrix.size(), n = matrix[0].size();
        int top = 0, bottom = m - 1, left = 0, right = n - 1;

        while (top <= bottom && left <= right) {
            // 上边：从左到右
            for (int j = left; j <= right; j++)
                ans.push_back(matrix[top][j]);
            // 右边：从上到下
            for (int i = top + 1; i <= bottom; i++)
                ans.push_back(matrix[i][right]);
            // 下边：从右到左（仅当还有多行）
            if (top < bottom) {
                for (int j = right - 1; j >= left; j--)
                    ans.push_back(matrix[bottom][j]);
            }
            // 左边：从下到上（仅当还有多列）
            if (left < right) {
                for (int i = bottom - 1; i > top; i--)
                    ans.push_back(matrix[i][left]);
            }
            top++;
            bottom--;
            left++;
            right--;
        }
        return ans;
    }
};
// 时间 O(m×n)，空间 O(1)（不计输出）""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记「单行/单列」判断：走完顶行和右列后，若 <code>top == bottom</code> 仍遍历底行，会把同一行元素重复加入；必须用 <code>if (top &lt; bottom)</code> 和 <code>if (left &lt; right)</code> 保护。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 方向数组 + <code>visited</code> 写法里，转向时机写错会导致死循环或漏元素；剥洋葱法用边界收缩，每格恰好访问一次，更不易错。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 右边循环应从 <code>top+1</code> 开始、左边从 <code>bottom-1</code> 到 <code>top+1</code>，否则四个角的元素会被重复收集。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单行</div>
    <code>matrix = [[1,2,3,4]] → [1,2,3,4]</code>（只走顶边，<code>top==bottom</code> 跳过底边）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单列</div>
    <code>matrix = [[1],[2],[3]] → [1,2,3]</code>（顶边后只走右列，<code>left==right</code> 跳过左边）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：1×1</div>
    <code>matrix = [[7]] → [7]</code>（一圈只收集一个元素）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：3×3 奇数方阵</div>
    <code>matrix = [[1,2,3],[4,5,6],[7,8,9]] → [1,2,3,6,9,8,7,4,5]</code>（中心 5 在第二圈单独收集）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：3×4 长方形</div>
    <code>matrix = [[1,2,3,4],[5,6,7,8],[9,10,11,12]] → [1,2,3,4,8,12,11,10,9,5,6,7]</code>（非方阵同样适用边界收缩）
</div>""",
    },

    "spiral-matrix-ii": {
        "type": "矩阵操作",
        "difficulty": "中等",
        "frontend_id": "59",
        "title": "螺旋矩阵 II",
        "time_complexity": "O(n²)",
        "space_complexity": "O(1)（不计输出矩阵）",
        "description": """<p>给你一个正整数 <code>n</code>，生成一个包含 <code>1</code> 到 <code>n²</code> 所有元素，且元素按<strong>顺时针螺旋顺序</strong>排列的 <code>n × n</code> 正方形矩阵 <code>matrix</code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：n = 3</div>
    <div class="example-output">输出：[[1,2,3],[8,9,4],[7,6,5]]</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：n = 1</div>
    <div class="example-output">输出：[[1]]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>matrix</code></td><td>list&lt;list&lt;int&gt;&gt;</td><td><b>定义</b>：待填充的 <code>n×n</code> 结果矩阵，初始为 0<br><b>维护</b>：按顺时针螺旋顺序，从外圈到内圈逐格写入 <code>1..n²</code><br><b>更新</b>：每写入一格 <code>matrix[i][j] = num</code> 后 <code>num++</code>，直至 <code>num &gt; n²</code></td></tr>
    <tr><td><code>num</code></td><td>int</td><td><b>定义</b>：下一个要写入矩阵的整数，初始为 1<br><b>维护</b>：沿当前圈的顶行→右列→底行→左列顺序递增赋值<br><b>更新</b>：每填一格 <code>num += 1</code>；当 <code>num &gt; n²</code> 时全部填完，可结束</td></tr>
    <tr><td><code>top, bottom</code></td><td>int</td><td><b>定义</b>：当前待填充子矩阵的上、下边界行号（含端点）<br><b>维护</b>：每完成一圈螺旋后 <code>top++</code>、<code>bottom--</code>，向内收缩一行<br><b>更新</b>：初始 <code>top=0, bottom=n-1</code>；循环条件 <code>num ≤ n²</code> 自然终止</td></tr>
    <tr><td><code>left, right</code></td><td>int</td><td><b>定义</b>：当前待填充子矩阵的左、右边界列号（含端点）<br><b>维护</b>：每完成一圈螺旋后 <code>left++</code>、<code>right--</code>，向内收缩一列<br><b>更新</b>：初始 <code>left=0, right=n-1</code>；与 <code>top/bottom</code> 共同框定当前「洋葱圈」</td></tr>
    <tr><td><code>i, j</code></td><td>int</td><td><b>定义</b>：沿当前边扫描时的行、列下标<br><b>维护</b>：四条边分别用 <code>for</code> 推进——上从左到右、右从上到下、下从右到左、左从下到上<br><b>更新</b>：每步写入 <code>matrix[i][j]</code> 并递增 <code>num</code>，与 #54 读螺旋顺序的遍历方向完全一致，只是从「读」变为「写」</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：模拟螺旋路径——从 <code>(0,0)</code> 出发，方向依次为右、下、左、上，遇边界或已填格就转向；需要 <code>visited[n][n]</code> 或判 0，时间 O(n²)，额外空间 O(n²)。</p>
<p class="thinking-step">2. 重复在哪里？方向数组写法每步都要判「是否出界 / 是否已填」，<code>n=1</code> 或单行单列时转向逻辑容易写错，调试成本高。</p>
<p class="thinking-step">3. 关键转化：本题与 #54「螺旋矩阵」互为逆过程——#54 按边界剥洋葱<strong>读</strong>元素，本题按同样顺序<strong>写</strong>数字；复用「四边 + 边界收缩」框架，把 <code>ans.append</code> 换成 <code>matrix[i][j]=num; num++</code> 即可。</p>
<p class="thinking-step">4. 手推 n=3：第一圈写入 1,2,3 → 4 → 5 → 6 → 7,8；收缩后第二圈只剩中心，顶行写入 9，得到 [[1,2,3],[8,9,4],[7,6,5]]。</p>
<p class="thinking-step">5. 边界条件：底行仅在 <code>top &lt; bottom</code> 时填充（避免与顶行重复）；左列仅在 <code>left &lt; right</code> 时填充（避免与右列重复）。<code>n=1</code> 时只走顶边一圈即结束。</p>""",
        "code_steps": """<p class="code-step">1. 创建 <code>n×n</code> 的零矩阵，初始化 <code>num=1</code>，<code>top=0, bottom=n-1, left=0, right=n-1</code></p>
<p class="code-step">2. 当 <code>num ≤ n²</code> 时循环（还有数字待填）</p>
<p class="code-step">3. <strong>上边</strong>：<code>for j in range(left, right+1)</code>，依次 <code>matrix[top][j]=num; num+=1</code></p>
<p class="code-step">4. <strong>右边</strong>：<code>for i in range(top+1, bottom+1)</code>，依次 <code>matrix[i][right]=num; num+=1</code></p>
<p class="code-step">5. 若 <code>top &lt; bottom</code>，<strong>下边</strong>从 <code>right-1</code> 到 <code>left</code> 逆序填充 <code>matrix[bottom][j]</code></p>
<p class="code-step">6. 若 <code>left &lt; right</code>，<strong>左边</strong>从 <code>bottom-1</code> 到 <code>top+1</code> 逆序填充 <code>matrix[i][left]</code></p>
<p class="code-step">7. 收缩边界 <code>top++, bottom--, left++, right--</code>，进入下一圈</p>
<p class="code-step">8. 返回 <code>matrix</code></p>""",
        "code_python": """class Solution:
    def generateMatrix(self, n: int) -> List[List[int]]:
        matrix = [[0] * n for _ in range(n)]
        num = 1
        top, bottom = 0, n - 1
        left, right = 0, n - 1

        while num <= n * n:
            # 上边：从左到右
            for j in range(left, right + 1):
                matrix[top][j] = num
                num += 1
            # 右边：从上到下（跳过顶角，已在上边填入）
            for i in range(top + 1, bottom + 1):
                matrix[i][right] = num
                num += 1
            # 下边：从右到左（仅当还有多行时）
            if top < bottom:
                for j in range(right - 1, left - 1, -1):
                    matrix[bottom][j] = num
                    num += 1
            # 左边：从下到上（仅当还有多列时）
            if left < right:
                for i in range(bottom - 1, top, -1):
                    matrix[i][left] = num
                    num += 1
            top += 1
            bottom -= 1
            left += 1
            right -= 1

        return matrix""",
        "code_cpp": """class Solution {
public:
    vector<vector<int>> generateMatrix(int n) {
        vector<vector<int>> matrix(n, vector<int>(n, 0));
        int num = 1;
        int top = 0, bottom = n - 1, left = 0, right = n - 1;

        while (num <= n * n) {
            // 上边：从左到右
            for (int j = left; j <= right; j++) {
                matrix[top][j] = num++;
            }
            // 右边：从上到下
            for (int i = top + 1; i <= bottom; i++) {
                matrix[i][right] = num++;
            }
            // 下边：从右到左（仅当还有多行时）
            if (top < bottom) {
                for (int j = right - 1; j >= left; j--) {
                    matrix[bottom][j] = num++;
                }
            }
            // 左边：从下到上（仅当还有多列时）
            if (left < right) {
                for (int i = bottom - 1; i > top; i--) {
                    matrix[i][left] = num++;
                }
            }
            top++;
            bottom--;
            left++;
            right--;
        }
        return matrix;
    }
};
// 时间 O(n²)，空间 O(1)（不计输出）""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记「单行/单列」判断：走完顶行和右列后，若 <code>top == bottom</code> 仍填底行，会把同一格重复写入；必须用 <code>if (top &lt; bottom)</code> 和 <code>if (left &lt; right)</code> 保护。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 与 #54 混淆方向：#54 是读已有矩阵，本题是写新矩阵；遍历顺序相同，但 #54 用 <code>append</code>，本题用递增 <code>num</code> 赋值。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 右边循环应从 <code>top+1</code> 开始、左边从 <code>bottom-1</code> 到 <code>top+1</code>，否则四个角的数字会被重复写入或覆盖。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：n = 1</div>
    <code>n = 1 → [[1]]</code>（只填顶边一格，循环一次即结束）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：n = 2</div>
    <code>n = 2 → [[1,2],[4,3]]</code>（两圈：外圈 1,2,3,4 中缺中心？实际 2×2 一圈填完 4 个数）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：n = 3 奇数方阵</div>
    <code>n = 3 → [[1,2,3],[8,9,4],[7,6,5]]</code>（中心 9 在第二圈单独填入）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：n = 4 偶数方阵</div>
    <code>外圈填 1..12，内圈填 13..16</code>（无单独中心格，全靠边界收缩）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：n = 20 上限</div>
    <code>共 400 格</code>，<code>O(n²)</code> 四边循环仍高效，无需担心超时
</div>""",
    },

    "jump-game": {
        "type": "贪心",
        "difficulty": "中等",
        "frontend_id": "55",
        "title": "跳跃游戏",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>给你一个非负整数数组 <code>nums</code>，你最初位于数组的 <strong>第一个下标</strong>。数组中的每个元素代表你在该位置可以跳跃的最大长度。</p>
<p>判断你是否能够到达最后一个下标，如果可以，返回 <code>true</code>；否则，返回 <code>false</code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [2,3,1,1,4]</div>
    <div class="example-output">输出：true</div>
    <div class="example-explain">可以先跳 1 步，从下标 0 到达下标 1，然后再从下标 1 跳 3 步到达最后一个下标。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [3,2,1,0,4]</div>
    <div class="example-output">输出：false</div>
    <div class="example-explain">无论怎样，总会到达下标为 3 的位置。但该下标的最大跳跃长度是 0，所以永远不可能到达最后一个下标。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>farthest</code></td><td>int</td><td><b>定义</b>：从起点出发，经过若干次合法跳跃后，<strong>最远能到达的下标</strong>（含该位置）<br><b>维护</b>：从左到右扫描时，每到一个可达位置 <code>i</code>，用 <code>i + nums[i]</code> 尝试扩展 <code>farthest</code><br><b>更新</b>：<code>farthest = max(farthest, i + nums[i])</code>；若最终 <code>farthest ≥ n-1</code> 则可达终点</td></tr>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：从左到右扫描的下标，代表「当前正在考察的落脚点」<br><b>维护</b>：<code>for i in range(n)</code>，只处理 <code>i ≤ farthest</code> 的位置（超出则说明此点不可达）<br><b>更新</b>：每轮用 <code>nums[i]</code> 更新 <code>farthest</code>；若 <code>i &gt; farthest</code> 提前返回 <code>false</code></td></tr>
    <tr><td><code>nums[i]</code></td><td>int</td><td><b>定义</b>：从下标 <code>i</code> 出发单次跳跃的最大步长<br><b>维护</b>：仅当 <code>i</code> 可达（<code>i ≤ farthest</code>）时才参与扩展<br><b>更新</b>：与 <code>i</code> 相加得到从 <code>i</code> 出发能跳到的最远下标，用于刷新 <code>farthest</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：从每个位置 DFS/BFS 枚举所有合法跳跃路径，看能否到达 <code>n-1</code>，状态空间指数级，<code>n=10⁴</code> 会超时。</p>
<p class="thinking-step">2. 重复在哪里？「从位置 <code>i</code> 能否到达终点」会被反复计算——典型 DP：<code>dp[i] = any(dp[j])</code> 对所有 <code>j&lt;i</code> 且 <code>j+nums[j]≥i</code>，朴素 O(n²)。</p>
<p class="thinking-step">3. 换个视角：我们不需要知道「最少几步」，只需知道「最远能到哪」——从左到右扫描，维护一个全局最远可达下标 <code>farthest</code>。</p>
<p class="thinking-step">4. 贪心关键：若当前 <code>i &gt; farthest</code>，说明连位置 <code>i</code> 都到不了，后面更不可能；否则用 <code>i + nums[i]</code> 扩展 <code>farthest</code>，扫完后看 <code>farthest</code> 是否 ≥ <code>n-1</code>。</p>
<p class="thinking-step">5. 正确性直觉：<code>farthest</code> 单调不减，且包含了「从起点经任意合法路径能到达的所有位置」的上界；一旦 <code>farthest ≥ n-1</code> 即存在一条路径到终点。</p>""",
        "code_steps": """<p class="code-step">1. 初始化 <code>farthest = 0</code>，<code>n = len(nums)</code></p>
<p class="code-step">2. 遍历 <code>i</code> 从 0 到 <code>n-1</code></p>
<p class="code-step">3. 若 <code>i &gt; farthest</code>，说明当前位置不可达，返回 <code>false</code></p>
<p class="code-step">4. 更新 <code>farthest = max(farthest, i + nums[i])</code></p>
<p class="code-step">5. 若 <code>farthest ≥ n-1</code>，可提前返回 <code>true</code>（可选优化）</p>
<p class="code-step">6. 循环结束返回 <code>true</code>（能扫完说明终点可达）</p>""",
        "code_python": """class Solution:
    def canJump(self, nums: List[int]) -> bool:
        farthest = 0
        n = len(nums)
        for i in range(n):
            if i > farthest:
                return False
            farthest = max(farthest, i + nums[i])
            if farthest >= n - 1:
                return True
        return True""",
        "code_cpp": """class Solution {
public:
    bool canJump(vector<int>& nums) {
        int farthest = 0;
        int n = nums.size();
        for (int i = 0; i < n; i++) {
            if (i > farthest) return false;
            farthest = max(farthest, i + nums[i]);
            if (farthest >= n - 1) return true;
        }
        return true;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记判断 <code>i &gt; farthest</code>：只更新 <code>farthest</code> 而不检查当前位置是否可达，会在 <code>[3,2,1,0,4]</code> 这类用例上误判为 <code>true</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 本题求<b>能否到达</b>，与 #45「跳跃游戏 II」（求最少跳跃次数）不同；后者需要按层结算 <code>steps</code>，不能混用。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> <code>nums[i]</code> 可以为 0：站在 0 步长处仍算「到达该位置」，只是无法继续向前扩展 <code>farthest</code>。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单元素</div>
    <code>nums = [0] → true</code>（已在终点，无需跳跃）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：一步直达</div>
    <code>nums = [1, 0] → true</code>（从下标 0 跳 1 步到终点）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：卡在中途</div>
    <code>nums = [3, 2, 1, 0, 4] → false</code>（最远只能到下标 3，<code>nums[3]=0</code> 无法继续前进）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：含零步长</div>
    <code>nums = [2, 0, 0, 1] → true</code>（经过若干 0 步长位置仍可到达终点）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：大跨度</div>
    <code>nums = [5, 0, 0, 0, 0] → true</code>（第一步即可覆盖全程）
</div>""",
    },
    "merge-intervals": {
        "type": "区间合并",
        "difficulty": "中等",
        "frontend_id": "56",
        "title": "合并区间",
        "time_complexity": "O(n log n)",
        "space_complexity": "O(log n)（排序栈空间，不计输出）",
        "description": """<p>以数组 <code>intervals</code> 表示若干个区间的集合，其中单个区间为 <code>intervals[i] = [start<sub>i</sub>, end<sub>i</sub>]</code>。请你合并所有重叠的区间，并返回 <em>一个不重叠的区间数组，该数组需恰好覆盖输入中的所有区间</em>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：intervals = [[1,3],[2,6],[8,10],[15,18]]</div>
    <div class="example-output">输出：[[1,6],[8,10],[15,18]]</div>
    <div class="example-explain">区间 [1,3] 和 [2,6] 重叠，将它们合并为 [1,6]。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：intervals = [[1,4],[4,5]]</div>
    <div class="example-output">输出：[[1,5]]</div>
    <div class="example-explain">区间 [1,4] 和 [4,5] 可被视为重叠区间（端点相接也算重叠）。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：intervals = [[4,7],[1,4]]</div>
    <div class="example-output">输出：[[1,7]]</div>
    <div class="example-explain">输入顺序不影响结果；排序后 [1,4] 与 [4,7] 端点相接，合并为 [1,7]。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>intervals</code></td><td>list&lt;list&lt;int&gt;&gt;</td><td><b>定义</b>：输入的区间集合，每个元素为 <code>[start, end]</code><br><b>维护</b>：处理前先按 <code>start</code> 升序排序，保证从左到右扫描时「当前区间起点 ≥ 已处理区间的起点」<br><b>更新</b>：<code>intervals.sort(key=lambda x: x[0])</code>；排序后线性扫描，不再回退</td></tr>
    <tr><td><code>ans</code></td><td>list&lt;list&lt;int&gt;&gt;</td><td><b>定义</b>：已合并完成的不重叠区间列表（输出结果）<br><b>维护</b>：始终按起点递增排列，且相邻区间互不相交<br><b>更新</b>：首个区间直接入 <code>ans</code>；后续若与 <code>ans[-1]</code> 重叠则扩展 <code>ans[-1][1]</code>，否则 append 新区间</td></tr>
    <tr><td><code>cur</code></td><td>list&lt;int&gt;</td><td><b>定义</b>：当前正在考察的区间 <code>[start, end]</code>（排序后的 <code>intervals[i]</code>）<br><b>维护</b>：每次循环取一个尚未并入 <code>ans</code> 的区间，与 <code>ans</code> 末尾比较<br><b>更新</b>：若 <code>cur[0] &lt;= ans[-1][1]</code> 则重叠，合并；否则 <code>ans.append(cur)</code></td></tr>
    <tr><td><code>ans[-1][1]</code></td><td>int</td><td><b>定义</b>：当前已合并块的最右端点（右边界）<br><b>维护</b>：合并时取 <code>max(原右端, cur[1])</code>，因为 <code>cur</code> 可能完全包含在块内也可能向右延伸<br><b>更新</b>：<code>ans[-1][1] = max(ans[-1][1], cur[1])</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：枚举所有区间对的交集关系，用并查集或图连通分量把「能互相重叠到达」的区间归为一组，再每组取 min(start) 和 max(end)——思路正确但实现繁琐，且 O(n²) 判重叠。</p>
<p class="thinking-step">2. 重复在哪里？若区间已按起点排序，判断「当前区间是否与已有合并块重叠」只需看 <strong>最后一个合并块</strong>，不必回溯检查 <code>ans</code> 中更早的区间——因为排序后若与更早块重叠，早就被合并进同一块了。</p>
<p class="thinking-step">3. 关键转化：先按 <code>start</code> 排序，再线性扫描。维护 <code>ans</code> 中最后一个区间；若 <code>cur[0] &lt;= ans[-1][1]</code> 说明重叠（含端点相接），扩展右端；否则开新区间。</p>
<p class="thinking-step">4. 重叠判定：排序后 <code>cur[0] &gt; ans[-1][1]</code> 即完全不重叠；否则合并。注意 <code>[1,4]</code> 与 <code>[4,5]</code> 中 <code>4 &lt;= 4</code> 算重叠，输出 <code>[1,5]</code>。</p>
<p class="thinking-step">5. 复杂度：排序 O(n log n) 主导；扫描 O(n)。空间除输出外主要是排序的 O(log n) 栈。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>intervals</code> 为空，直接返回空列表</p>
<p class="code-step">2. 按每个区间的起点 <code>intervals[i][0]</code> 升序排序</p>
<p class="code-step">3. 初始化 <code>ans = [intervals[0]]</code></p>
<p class="code-step">4. 遍历 <code>intervals[1:]</code> 中的每个 <code>cur</code></p>
<p class="code-step">5. 若 <code>cur[0] &lt;= ans[-1][1]</code>，重叠：更新 <code>ans[-1][1] = max(ans[-1][1], cur[1])</code></p>
<p class="code-step">6. 否则 <code>ans.append(cur)</code>，开始新的合并块</p>
<p class="code-step">7. 返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def merge(self, intervals: List[List[int]]) -> List[List[int]]:
        if not intervals:
            return []
        intervals.sort(key=lambda x: x[0])
        ans = [intervals[0]]
        for cur in intervals[1:]:
            if cur[0] <= ans[-1][1]:
                ans[-1][1] = max(ans[-1][1], cur[1])
            else:
                ans.append(cur)
        return ans""",
        "code_cpp": """class Solution {
public:
    vector<vector<int>> merge(vector<vector<int>>& intervals) {
        if (intervals.empty()) return {};
        sort(intervals.begin(), intervals.end(),
             [](const vector<int>& a, const vector<int>& b) {
                 return a[0] < b[0];
             });
        vector<vector<int>> ans;
        ans.push_back(intervals[0]);
        for (int i = 1; i < intervals.size(); i++) {
            auto& cur = intervals[i];
            if (cur[0] <= ans.back()[1]) {
                ans.back()[1] = max(ans.back()[1], cur[1]);
            } else {
                ans.push_back(cur);
            }
        }
        return ans;
    }
};
// 时间 O(n log n)，空间 O(log n)（排序栈，不计输出）""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记排序：输入顺序任意（如示例 3 <code>[[4,7],[1,4]]</code>），不排序就无法用「只看最后一个合并块」的线性策略。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 重叠条件写错：本题端点相接算重叠，应是 <code>cur[0] &lt;= ans[-1][1]</code>，不能写成 <code>&lt;</code>，否则 <code>[1,4],[4,5]</code> 无法合并。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 合并时只取 <code>cur[1]</code> 而不与 <code>ans[-1][1]</code> 取 max：当 <code>cur</code> 完全落在已有块内部时（如 <code>[1,10]</code> 后跟 <code>[2,3]</code>），右端点会被错误缩短。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单个区间</div>
    <code>intervals = [[1,4]] → [[1,4]]</code>（无需合并，直接返回）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：全部重叠成一块</div>
    <code>intervals = [[1,4],[2,3],[3,6]] → [[1,6]]</code>（排序后依次合并）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：端点相接</div>
    <code>intervals = [[1,4],[4,5]] → [[1,5]]</code>（<code>4 &lt;= 4</code> 视为重叠）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：互不重叠</div>
    <code>intervals = [[1,2],[3,4],[5,6]] → [[1,2],[3,4],[5,6]]</code>（每个区间独立成块）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：乱序输入</div>
    <code>intervals = [[4,7],[1,4]] → [[1,7]]</code>（排序后与前述逻辑一致）
</div>""",
    },
    "insert-interval": {
        "type": "区间合并",
        "difficulty": "中等",
        "frontend_id": "57",
        "title": "插入区间",
        "time_complexity": "O(n)",
        "space_complexity": "O(n)（输出数组，不计输入）",
        "description": """<p>给你一个<strong>无重叠的</strong>、按照区间起始端点排序的区间列表 <code>intervals</code>，其中 <code>intervals[i] = [start<sub>i</sub>, end<sub>i</sub>]</code> 表示第 <code>i</code> 个区间的开始和结束，并且 <code>intervals</code> 按照 <code>start<sub>i</sub></code> 升序排列。同样给定一个区间 <code>newInterval = [start, end]</code> 表示另一个区间的开始和结束。</p>
<p>如果两个区间 <strong>至少</strong> 共享一个点，则认为它们是重叠的。</p>
<p>在 <code>intervals</code> 中插入区间 <code>newInterval</code>，使得 <code>intervals</code> 依然按照 <code>start<sub>i</sub></code> 升序排列，且区间之间不重叠（如果有必要的话，可以合并区间）。</p>
<p>返回插入之后的 <code>intervals</code>。</p>
<p><strong>注意</strong> 你不需要原地修改 <code>intervals</code>。你可以创建一个新数组然后返回它。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：intervals = [[1,3],[6,9]], newInterval = [2,5]</div>
    <div class="example-output">输出：[[1,5],[6,9]]</div>
    <div class="example-explain">新区间 [2,5] 与 [1,3] 重叠，合并为 [1,5]；[6,9] 在右侧无重叠，直接保留。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：intervals = [[1,2],[3,5],[6,7],[8,10],[12,16]], newInterval = [4,8]</div>
    <div class="example-output">输出：[[1,2],[3,10],[12,16]]</div>
    <div class="example-explain">新区间 [4,8] 与 [3,5]、[6,7]、[8,10] 均重叠（端点 8 与 [8,10] 相接也算重叠），合并为 [3,10]。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>intervals</code></td><td>list&lt;list&lt;int&gt;&gt;</td><td><b>定义</b>：已按起点升序、两两不重叠的区间列表<br><b>维护</b>：从左到右线性扫描，用指针 <code>i</code> 标记当前考察位置，不回溯<br><b>更新</b>：每轮根据与 <code>newInterval</code> 的位置关系，将区间归入「左侧无重叠 / 待合并 / 右侧无重叠」三类之一</td></tr>
    <tr><td><code>newInterval</code></td><td>list&lt;int&gt;</td><td><b>定义</b>：待插入的新区间 <code>[start, end]</code><br><b>维护</b>：在合并阶段不断扩展左右端点，直到与所有重叠区间融合成一块<br><b>更新</b>：<code>newInterval[0] = min(newInterval[0], intervals[i][0])</code>；<code>newInterval[1] = max(newInterval[1], intervals[i][1])</code></td></tr>
    <tr><td><code>ans</code></td><td>list&lt;list&lt;int&gt;&gt;</td><td><b>定义</b>：插入并合并后的结果区间列表<br><b>维护</b>：始终按起点递增，且相邻区间互不相交<br><b>更新</b>：阶段一 append 左侧区间；阶段二结束后 append 合并后的 <code>newInterval</code>；阶段三 append 剩余右侧区间</td></tr>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：扫描 <code>intervals</code> 的下标指针<br><b>维护</b>：单调递增，每个区间最多访问一次<br><b>更新</b>：每处理完一个区间 <code>i += 1</code>；三阶段共用同一指针，自然衔接</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：把 <code>newInterval</code> 插入 <code>intervals</code> 合适位置，再调用上一题「合并区间」的排序+扫描——可行但多了一次 O(n log n) 排序，而本题输入<strong>已经有序</strong>，浪费了结构信息。</p>
<p class="thinking-step">2. 重复在哪里？合并区间需要排序是因为输入乱序；本题 <code>intervals</code> 已按起点升序且无重叠，插入只需<strong>一次线性扫描</strong>，按与 <code>newInterval</code> 的相对位置分三段处理。</p>
<p class="thinking-step">3. 关键转化：三阶段扫描——(1) 所有终点 &lt; <code>newInterval[0]</code> 的区间直接入 <code>ans</code>；(2) 所有与 <code>newInterval</code> 重叠的区间不断扩展 <code>newInterval</code> 的左右端点；(3) 将合并后的 <code>newInterval</code> 入 <code>ans</code>，再把剩余区间依次 append。</p>
<p class="thinking-step">4. 重叠判定：因 <code>intervals</code> 有序，阶段二条件为 <code>intervals[i][0] &lt;= newInterval[1]</code>（新区间右端点尚未被当前区间起点越过）。注意端点相接算重叠，与合并区间题一致。</p>
<p class="thinking-step">5. 复杂度：每个区间访问一次，O(n) 时间、O(n) 输出空间——比「插入后重排+合并」更优。</p>""",
        "code_steps": """<p class="code-step">1. 初始化 <code>ans = []</code>，<code>i = 0</code>，<code>n = len(intervals)</code></p>
<p class="code-step">2. <strong>阶段一</strong>：当 <code>i &lt; n</code> 且 <code>intervals[i][1] &lt; newInterval[0]</code>，将 <code>intervals[i]</code> 加入 <code>ans</code>，<code>i += 1</code></p>
<p class="code-step">3. <strong>阶段二</strong>：当 <code>i &lt; n</code> 且 <code>intervals[i][0] &lt;= newInterval[1]</code>，合并：<code>newInterval[0] = min(...)</code>，<code>newInterval[1] = max(...)</code>，<code>i += 1</code></p>
<p class="code-step">4. 将合并后的 <code>newInterval</code> 加入 <code>ans</code></p>
<p class="code-step">5. <strong>阶段三</strong>：将 <code>intervals[i:]</code> 剩余区间依次加入 <code>ans</code></p>
<p class="code-step">6. 返回 <code>ans</code>（若 <code>intervals</code> 为空，阶段一、二跳过，直接返回 <code>[newInterval]</code>）</p>""",
        "code_python": """class Solution:
    def insert(self, intervals: List[List[int]], newInterval: List[int]) -> List[List[int]]:
        ans = []
        i, n = 0, len(intervals)
        # 阶段一：完全在 newInterval 左侧的区间
        while i < n and intervals[i][1] < newInterval[0]:
            ans.append(intervals[i])
            i += 1
        # 阶段二：与 newInterval 重叠，不断扩展
        while i < n and intervals[i][0] <= newInterval[1]:
            newInterval[0] = min(newInterval[0], intervals[i][0])
            newInterval[1] = max(newInterval[1], intervals[i][1])
            i += 1
        ans.append(newInterval)
        # 阶段三：剩余右侧区间
        while i < n:
            ans.append(intervals[i])
            i += 1
        return ans""",
        "code_cpp": """class Solution {
public:
    vector<vector<int>> insert(vector<vector<int>>& intervals, vector<int>& newInterval) {
        vector<vector<int>> ans;
        int i = 0, n = intervals.size();
        // 阶段一：完全在 newInterval 左侧
        while (i < n && intervals[i][1] < newInterval[0]) {
            ans.push_back(intervals[i]);
            i++;
        }
        // 阶段二：重叠合并
        while (i < n && intervals[i][0] <= newInterval[1]) {
            newInterval[0] = min(newInterval[0], intervals[i][0]);
            newInterval[1] = max(newInterval[1], intervals[i][1]);
            i++;
        }
        ans.push_back(newInterval);
        // 阶段三：剩余右侧
        while (i < n) {
            ans.push_back(intervals[i]);
            i++;
        }
        return ans;
    }
};
// 时间 O(n)，空间 O(n)（输出数组）""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 阶段一条件写成 <code>&lt;=</code>：应为 <code>intervals[i][1] &lt; newInterval[0]</code>，若用 <code>&lt;=</code> 会把端点相接的区间错误地留在阶段一而不合并（如 <code>[1,3]</code> 与 <code>[3,5]</code>）。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 阶段二条件写成 <code>&lt;</code>：应为 <code>intervals[i][0] &lt;= newInterval[1]</code>，否则端点相接（如 <code>newInterval=[4,8]</code> 与 <code>[8,10]</code>）无法合并。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记在阶段二结束后 append <code>newInterval</code>：合并后的新区间必须显式入 <code>ans</code>，否则结果缺少插入块。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空列表</div>
    <code>intervals = [], newInterval = [5,7] → [[5,7]]</code>（直接返回新区间）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：插入在最左侧</div>
    <code>intervals = [[3,5],[12,15]], newInterval = [1,2] → [[1,2],[3,5],[12,15]]</code>（阶段一无元素，不合并，直接 append 后接原列表）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：插入在最右侧</div>
    <code>intervals = [[1,2],[3,5]], newInterval = [6,8] → [[1,2],[3,5],[6,8]]</code>（阶段二无重叠，append 新区间后阶段三为空）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：与多个区间连续合并</div>
    <code>intervals = [[1,2],[3,5],[6,7],[8,10],[12,16]], newInterval = [4,8] → [[1,2],[3,10],[12,16]]</code>（阶段二循环多次扩展）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：新区间完全包含已有区间</div>
    <code>intervals = [[3,5]], newInterval = [1,10] → [[1,10]]</code>（合并后新区间吞掉原区间）
</div>""",
    },
    "length-of-last-word": {
        "type": "字符串模拟",
        "difficulty": "简单",
        "frontend_id": "58",
        "title": "最后一个单词的长度",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>给你一个字符串 <code>s</code>，由若干单词组成，单词前后用一些空格字符隔开。返回字符串中 <strong>最后一个</strong> 单词的长度。</p>
<p><strong>单词</strong> 是指仅由字母组成、不包含任何空格字符的最大子字符串。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：s = "Hello World"</div>
    <div class="example-output">输出：5</div>
    <div class="example-explain">最后一个单词是「World」，长度为 5。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：s = "   fly me   to   the moon  "</div>
    <div class="example-output">输出：4</div>
    <div class="example-explain">末尾有多余空格，最后一个单词是「moon」，长度为 4。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：s = "luffy is still joyboy"</div>
    <div class="example-output">输出：6</div>
    <div class="example-explain">最后一个单词是长度为 6 的「joyboy」。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：从字符串末尾向左扫描的下标指针<br><b>维护</b>：初始为 <code>len(s) - 1</code>，单调递减，每个字符最多访问一次<br><b>更新</b>：跳过尾部空格时 <code>i--</code>；统计单词长度时每遇到一个字母 <code>i--</code> 且 <code>cnt++</code></td></tr>
    <tr><td><code>cnt</code></td><td>int</td><td><b>定义</b>：当前已扫描到的最后一个单词的字符个数<br><b>维护</b>：初始为 0；仅在「连续非空格段」内递增<br><b>更新</b>：当 <code>s[i] != ' '</code> 时 <code>cnt += 1</code>；遇到空格或 <code>i &lt; 0</code> 时停止，<code>cnt</code> 即为答案</td></tr>
    <tr><td><code>s</code></td><td>str</td><td><b>定义</b>：输入字符串，由英文字母与空格组成，至少含一个单词<br><b>维护</b>：只读，通过 <code>s[i]</code> 判断当前字符是字母还是空格<br><b>更新</b>：不修改原串；尾部空格与单词间空格均通过 <code>i</code> 的左移跳过</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：按空格 <code>split</code> 成单词数组，取最后一个元素的长度——逻辑正确，但会构造中间数组，空间 O(n)，且从左到右处理了所有单词，而我们只关心最后一个。</p>
<p class="thinking-step">2. 重复在哪里？从左扫描需要区分「当前在第几个单词」，末尾还有多余空格时还要额外判断「是否已越过最后一个单词」；其实答案只取决于<strong>从右往左第一个连续字母段</strong>的长度。</p>
<p class="thinking-step">3. 关键转化：指针 <code>i</code> 从末尾出发，先跳过所有尾部空格，再统计连续非空格字符个数即为最后一个单词长度。</p>
<p class="thinking-step">4. 手推 <code>"   fly me   to   the moon  "</code>：<code>i</code> 从末尾跳过两个空格，停在 <code>'n'</code>，依次数 <code>m,o,o,n</code> 得 <code>cnt=4</code>，再遇到空格停止。</p>
<p class="thinking-step">5. 只需一次线性扫描，时间 O(n)、额外空间 O(1)；题面保证至少有一个单词，故跳过尾部空格后一定能数到至少一个字母。</p>""",
        "code_steps": """<p class="code-step">1. 令 <code>i = len(s) - 1</code>，<code>cnt = 0</code></p>
<p class="code-step">2. <strong>跳过尾部空格</strong>：当 <code>i &gt;= 0</code> 且 <code>s[i] == ' '</code> 时，<code>i -= 1</code></p>
<p class="code-step">3. <strong>统计最后一个单词</strong>：当 <code>i &gt;= 0</code> 且 <code>s[i] != ' '</code> 时，<code>cnt += 1</code>，<code>i -= 1</code></p>
<p class="code-step">4. 返回 <code>cnt</code></p>""",
        "code_python": """class Solution:
    def lengthOfLastWord(self, s: str) -> int:
        i = len(s) - 1
        # 跳过末尾空格
        while i >= 0 and s[i] == ' ':
            i -= 1
        cnt = 0
        # 统计最后一个单词长度
        while i >= 0 and s[i] != ' ':
            cnt += 1
            i -= 1
        return cnt""",
        "code_cpp": """class Solution {
public:
    int lengthOfLastWord(string s) {
        int i = (int)s.size() - 1;
        // 跳过末尾空格
        while (i >= 0 && s[i] == ' ') --i;
        int cnt = 0;
        // 统计最后一个单词长度
        while (i >= 0 && s[i] != ' ') {
            ++cnt;
            --i;
        }
        return cnt;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记跳过<strong>尾部空格</strong>：若直接从末尾计数，会把末尾空格也算进长度，如 <code>"moon  "</code> 会错成 2 而非 4。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 用 <code>split()</code> 时写成 <code>split(' ')</code>：连续空格会产生空串，最后一个「单词」可能是空字符串，导致长度为 0。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 从左扫描时 off-by-one：需要额外状态判断「是否已进入最后一个单词」，逻辑比从右扫描更绕，容易写错边界。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：标准两词</div>
    <code>s = "Hello World" → 5</code>（最后一个单词 World）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：末尾多余空格</div>
    <code>s = "   fly me   to   the moon  " → 4</code>（必须先跳过尾部空格再计数）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：仅一个单词</div>
    <code>s = "a" → 1</code>；<code>s = "word" → 4</code>（跳过空格循环 0 次，直接进入计数）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：单词间多空格</div>
    <code>s = "a   b" → 1</code>（只数最后一个字母段 b）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：较长单词</div>
    <code>s = "luffy is still joyboy" → 6</code>（joyboy 共 6 个字母）
</div>""",
    },

    "permutation-sequence": {
        "type": "数学模拟",
        "difficulty": "困难",
        "frontend_id": "60",
        "title": "排列序列",
        "time_complexity": "O(n²)",
        "space_complexity": "O(n)",
        "description": """<p>给出集合 <code>[1,2,3,...,n]</code>，其所有元素共有 <code>n!</code> 种排列。</p>
<p>按大小顺序列出所有排列情况，并一一标记，当 <code>n = 3</code> 时，所有排列如下：</p>
<ol>
<li><code>"123"</code></li>
<li><code>"132"</code></li>
<li><code>"213"</code></li>
<li><code>"231"</code></li>
<li><code>"312"</code></li>
<li><code>"321"</code></li>
</ol>
<p>给定 <code>n</code> 和 <code>k</code>，返回第 <code>k</code> 个排列。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：n = 3, k = 3</div>
    <div class="example-output">输出："213"</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：n = 4, k = 9</div>
    <div class="example-output">输出："2314"</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：n = 3, k = 1</div>
    <div class="example-output">输出："123"</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>fact</code></td><td>list&lt;int&gt;</td><td><b>定义</b>：阶乘表，<code>fact[i] = i!</code>，用于计算「固定前若干位后，剩余位有多少种排列」<br><b>维护</b>：预处理 <code>fact[0]=1</code>，递推 <code>fact[i]=fact[i-1]*i</code>，最大用到 <code>fact[n-1]</code><br><b>更新</b>：只读；第 <code>i</code> 位（0-indexed）每个候选数字对应 <code>fact[n-1-i]</code> 种后续排列</td></tr>
    <tr><td><code>k</code></td><td>int</td><td><b>定义</b>：目标排列在字典序中的<strong>排名</strong>（题面从 1 开始）<br><b>维护</b>：进入循环前先 <code>k -= 1</code> 转为 0-indexed，便于整除取商<br><b>更新</b>：每确定一位数字后 <code>k %= fact[n-1-i]</code>，把问题缩小到该前缀下的第 <code>k</code> 个子排列</td></tr>
    <tr><td><code>available</code></td><td>list&lt;int&gt;</td><td><b>定义</b>：尚未使用的数字集合，初始为 <code>[1,2,...,n]</code><br><b>维护</b>：按字典序排列；每确定一位就从列表中<strong>删除</strong>已选数字<br><b>更新</b>：第 <code>i</code> 位选 <code>available[idx]</code> 后 <code>pop(idx)</code>，保证后续只在剩余数字中选</td></tr>
    <tr><td><code>idx</code></td><td>int</td><td><b>定义</b>：当前位应选 <code>available</code> 中第几个数字（0-indexed）<br><b>维护</b>：<code>idx = k // fact[n-1-i]</code>——每块大小为 <code>fact[n-1-i]</code>，商即块编号<br><b>更新</b>：每轮重新计算；<code>n=3,k=3</code> 时第一位 <code>idx=1</code> 选数字 2</td></tr>
    <tr><td><code>ans</code></td><td>str</td><td><b>定义</b>：已确定前缀的排列字符串<br><b>维护</b>：从左到右逐位追加 <code>available[idx]</code> 的字符<br><b>更新</b>：循环 <code>n</code> 次后 <code>len(ans)==n</code>，即为第 <code>k</code> 个排列</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：用 #46「全排列」回溯生成全部 <code>n!</code> 个排列，排序后取第 <code>k</code> 个——<code>n=9</code> 时 <code>9!≈36万</code> 尚可，但思路笨重且浪费。</p>
<p class="thinking-step">2. 重复在哪里？我们不需要列出所有排列，只需<strong>定位第 k 个</strong>——字典序排列有固定规律：以 1 开头的有 <code>(n-1)!</code> 个，以 2 开头的也有 <code>(n-1)!</code> 个，以此类推。</p>
<p class="thinking-step">3. 关键转化：逐位确定——第 1 位选第 <code>k // (n-1)!</code> 小的可用数字；更新 <code>k %= (n-1)!</code> 后在剩余数字中重复，直到填完 <code>n</code> 位。</p>
<p class="thinking-step">4. 手推 <code>n=3, k=3</code>：<code>k</code> 转 0-index 得 2；第 1 位块大小 <code>2!=2</code>，<code>idx=2//2=1</code> 选 2；<code>k=0</code>，剩余 [1,3] 依次填得 "213"。</p>
<p class="thinking-step">5. 与 #31「下一个排列」对比：#31 给定排列求下一个，本题给定排名求排列——本质都是<strong>字典序与阶乘分解</strong>的互逆操作。</p>""",
        "code_steps": """<p class="code-step">1. 预处理阶乘表 <code>fact[0..n]</code>，其中 <code>fact[i]=i!</code></p>
<p class="code-step">2. 初始化 <code>available = [1,2,...,n]</code>，<code>ans = ""</code>，令 <code>k -= 1</code>（转为 0-indexed）</p>
<p class="code-step">3. 循环 <code>i</code> 从 0 到 <code>n-1</code>（逐位填第 <code>i</code> 个字符）</p>
<p class="code-step">4. 计算块大小 <code>block = fact[n - 1 - i]</code></p>
<p class="code-step">5. <code>idx = k // block</code>，将 <code>available[idx]</code> 追加到 <code>ans</code></p>
<p class="code-step">6. 从 <code>available</code> 中删除已选数字，更新 <code>k = k % block</code></p>
<p class="code-step">7. 循环结束后返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def getPermutation(self, n: int, k: int) -> str:
        fact = [1] * (n + 1)
        for i in range(2, n + 1):
            fact[i] = fact[i - 1] * i

        available = list(range(1, n + 1))
        k -= 1  # 转为 0-indexed
        ans = []

        for i in range(n):
            block = fact[n - 1 - i]
            idx = k // block
            ans.append(str(available[idx]))
            available.pop(idx)
            k %= block

        return "".join(ans)""",
        "code_cpp": """class Solution {
public:
    string getPermutation(int n, int k) {
        vector<int> fact(n + 1, 1);
        for (int i = 2; i <= n; i++) {
            fact[i] = fact[i - 1] * i;
        }

        vector<int> available(n);
        iota(available.begin(), available.end(), 1);
        k--;  // 转为 0-indexed
        string ans;

        for (int i = 0; i < n; i++) {
            int block = fact[n - 1 - i];
            int idx = k / block;
            ans += to_string(available[idx]);
            available.erase(available.begin() + idx);
            k %= block;
        }
        return ans;
    }
};
// 时间 O(n²)（erase 为 O(n)），空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记 <code>k -= 1</code>：题面 <code>k</code> 从 1 开始，不转换会导致第 1 个排列算成第 2 个，如 <code>n=3,k=1</code> 会错成 "132" 而非 "123"。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 块大小用错下标：第 <code>i</code> 位（0-indexed）的块大小是 <code>fact[n-1-i]</code>，不是 <code>fact[n-i]</code> 或 <code>fact[i]</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 与 #46「全排列」混淆：#46 是枚举所有排列，本题是<strong>按排名直接构造</strong>一个排列，不需要回溯或 <code>used</code> 数组。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：第 1 个排列</div>
    <code>n = 3, k = 1 → "123"</code>（字典序最小，<code>k-1=0</code> 每位 <code>idx=0</code>）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：最后一个排列</div>
    <code>n = 3, k = 6 → "321"</code>（<code>3!=6</code>，<code>k-1=5</code> 每位选最大可用数字）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：中间排名</div>
    <code>n = 4, k = 9 → "2314"</code>（验证阶乘分块：<code>8//6=1</code> 选 2，<code>2//2=1</code> 选 3）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：n = 1</div>
    <code>n = 1, k = 1 → "1"</code>（仅一种排列，循环一次即结束）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：n = 9 上限</div>
    <code>9! = 362880</code>，<code>fact[8]</code> 在 int 范围内；<code>O(n²)</code> 共 81 次操作，远低于时限
</div>""",
    },

    "rotate-list": {
        "type": "链表指针",
        "difficulty": "中等",
        "frontend_id": "61",
        "title": "旋转链表",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>给你一个链表的头节点 <code>head</code>，旋转链表，将链表每个节点向右移动 <code>k</code> 个位置。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：head = [1,2,3,4,5], k = 2</div>
    <div class="example-output">输出：[4,5,1,2,3]</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：head = [0,1,2], k = 4</div>
    <div class="example-output">输出：[2,0,1]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>n</code></td><td>int</td><td><b>定义</b>：链表节点总数<br><b>维护</b>：一遍遍历从 1 累加到尾节点，同时记录 <code>tail</code><br><b>更新</b>：遍历结束后只读；用于 <code>k %= n</code> 和定位新头位置 <code>n - k</code></td></tr>
    <tr><td><code>tail</code></td><td>ListNode*</td><td><b>定义</b>：原链表的最后一个节点<br><b>维护</b>：遍历时 <code>cur</code> 每次前进，最终停在末尾<br><b>更新</b>：执行 <code>tail.next = head</code> 把链表首尾相接成环，为「一次走到新头」创造条件</td></tr>
    <tr><td><code>k</code></td><td>int</td><td><b>定义</b>：题面给出的右移步数<br><b>维护</b>：先 <code>k %= n</code> 取有效旋转量；若 <code>k == 0</code> 则无需旋转<br><b>更新</b>：有效步数决定新头在环上距原头 <code>n - k</code> 步的位置</td></tr>
    <tr><td><code>cur</code></td><td>ListNode*</td><td><b>定义</b>：环上行走指针，初始为 <code>head</code><br><b>维护</b>：从原头出发，在成环后向前走 <code>n - k</code> 步<br><b>更新</b>：停下时 <code>cur</code> 即为新头 <code>new_head</code>；其前驱 <code>new_tail</code> 负责断环</td></tr>
    <tr><td><code>new_tail</code></td><td>ListNode*</td><td><b>定义</b>：旋转后新链表的尾节点，即新头的前驱<br><b>维护</b>：在环上走到 <code>new_head</code> 的前一个节点（走 <code>n - k - 1</code> 步）<br><b>更新</b>：执行 <code>new_tail.next = None</code> 断开环，返回 <code>new_head</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：把每个节点向右移 k 次，每次把尾节点摘下来插到头部——能过但 <code>O(n·k)</code>，<code>k</code> 可达 <code>2×10⁹</code> 会超时。</p>
<p class="thinking-step">2. 重复在哪里？右移 k 步等价于「最后 k 个节点整体搬到前面」；若链表长为 n，实际只需旋转 <code>k % n</code> 步，<code>k ≥ n</code> 时效果与 <code>k % n</code> 相同（示例 2：<code>k=4, n=3</code> → 有效 k=1）。</p>
<p class="thinking-step">3. 关键观察：新头是原链表中<strong>正数第 n-k+1 个</strong>节点（0-indexed 为第 <code>n-k</code> 个）。例如 <code>[1,2,3,4,5], k=2</code>：新头为 4，即走 <code>5-2=3</code> 步。</p>
<p class="thinking-step">4. 成环技巧：把 <code>tail.next = head</code> 连成环后，从 head 走 <code>n-k</code> 步即到新头；新尾是新头的前驱，断环 <code>new_tail.next = None</code> 即可。</p>
<p class="thinking-step">5. 与 #19「删除倒数第 N 个」对比：#19 用双指针间距定位节点，本题用「先数长度、再成环一次定位」——都是 O(n) 一遍或两遍，核心都是<strong>利用长度信息避免重复遍历</strong>。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>head</code> 为空或只有一个节点，直接返回</p>
<p class="code-step">2. 一遍遍历：统计长度 <code>n</code>，记录尾节点 <code>tail</code></p>
<p class="code-step">3. 有效旋转量：<code>k %= n</code>；若 <code>k == 0</code> 返回 <code>head</code></p>
<p class="code-step">4. 成环：<code>tail.next = head</code></p>
<p class="code-step">5. 从 <code>head</code> 走 <code>n - k - 1</code> 步得到 <code>new_tail</code></p>
<p class="code-step">6. <code>new_head = new_tail.next</code>，断环 <code>new_tail.next = None</code></p>
<p class="code-step">7. 返回 <code>new_head</code></p>""",
        "code_python": """# Definition for singly-linked list.
# class ListNode:
#     def __init__(self, val=0, next=None):
#         self.val = val
#         self.next = next

class Solution:
    def rotateRight(self, head: Optional[ListNode], k: int) -> Optional[ListNode]:
        if not head or not head.next:
            return head

        # 统计长度并找到尾节点
        n = 1
        tail = head
        while tail.next:
            tail = tail.next
            n += 1

        k %= n
        if k == 0:
            return head

        # 成环，定位新尾（新头的前驱）
        tail.next = head
        cur = head
        for _ in range(n - k - 1):
            cur = cur.next

        new_head = cur.next
        cur.next = None  # 断环
        return new_head""",
        "code_cpp": """class Solution {
public:
    ListNode* rotateRight(ListNode* head, int k) {
        if (!head || !head->next) return head;

        int n = 1;
        ListNode* tail = head;
        while (tail->next) {
            tail = tail->next;
            n++;
        }

        k %= n;
        if (k == 0) return head;

        tail->next = head;  // 成环
        ListNode* cur = head;
        for (int i = 0; i < n - k - 1; i++)
            cur = cur->next;

        ListNode* newHead = cur->next;
        cur->next = nullptr;  // 断环
        return newHead;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记 <code>k %= n</code>：<code>k</code> 可达 <code>2×10⁹</code>，且 <code>k ≥ n</code> 时旋转等价于 <code>k % n</code>（如 <code>k=4, n=3</code> 只需转 1 步）。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> <code>k == 0</code> 时未提前返回：有效旋转量为 0 时链表不变，无需成环断环，直接返回 <code>head</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 走路步数错误：新尾在环上距原头 <code>n - k - 1</code> 步（不是 <code>n - k</code> 或 <code>k</code>），走多了新头会错位。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：k 大于链表长度</div>
    <code>head = [0,1,2], k = 4 → [2,0,1]</code>（<code>4 % 3 = 1</code>，等价于右移 1 步）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：k 为 0 或 n 的倍数</div>
    <code>head = [1,2,3], k = 3 → [1,2,3]</code>（<code>3 % 3 = 0</code>，链表不变）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：空链表 / 单节点</div>
    <code>head = [], k = 0 → []</code>；<code>head = [1], k = 5 → [1]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：k = 1（最小有效旋转）</div>
    <code>head = [1,2,3,4,5], k = 1 → [5,1,2,3,4]</code>（尾节点 5 移到头部）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：k = n - 1（几乎全部旋转）</div>
    <code>head = [1,2,3,4,5], k = 4 → [2,3,4,5,1]</code>（仅首节点移到末尾）
</div>""",
    },

    "unique-binary-search-trees-ii": {
        "type": "回溯",
        "difficulty": "中等",
        "frontend_id": "95",
        "title": "不同的二叉搜索树 II",
        "time_complexity": "O(4^n / n^(3/2))（与卡特兰数同阶的树枚举；n≤8 时输出规模可控）",
        "space_complexity": "O(n)（递归深度，不计输出树节点）",
        "description": """<p>给你一个整数 <code>n</code>，请你生成并返回所有由 <code>n</code> 个节点组成且节点值从 <code>1</code> 到 <code>n</code> 互不相同的不同 <strong>二叉搜索树</strong>。可以按 <strong>任意顺序</strong> 返回答案。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：n = 3</div>
    <div class="example-output">输出：[[1,null,2,null,3],[1,null,3,2],[2,1,3],[3,1,null,null,2],[3,2,null,1]]</div>
    <div class="example-explain">共 5 棵结构不同的 BST（卡特兰数 C<sub>3</sub>=5），节点值固定为 1、2、3。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：n = 1</div>
    <div class="example-output">输出：[[1]]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>start</code> / <code>end</code></td><td>int</td><td><b>定义</b>：当前子树允许使用的节点值闭区间 <code>[start, end]</code><br><b>维护</b>：BST 性质要求左子树值 &lt; 根 &lt; 右子树，故选根 <code>i</code> 后左区间为 <code>[start, i-1]</code>、右区间为 <code>[i+1, end]</code><br><b>更新</b>：顶层调用 <code>build(1, n)</code>；每轮根候选 <code>i</code> 遍历 <code>start..end</code></td></tr>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：本轮作为子树根节点的值<br><b>维护</b>：根值一旦确定，左右子树只能在其值域两侧递归生成<br><b>更新</b>：<code>for i in range(start, end+1)</code> 枚举所有可能根</td></tr>
    <tr><td><code>lefts</code> / <code>rights</code></td><td>list&lt;TreeNode?&gt;</td><td><b>定义</b>：左（右）子树在对应区间上能生成的所有 BST 根节点列表<br><b>维护</b>：空区间返回 <code>[None]</code>，表示「空子树」也要参与拼接<br><b>更新</b>：<code>lefts = build(start, i-1)</code>，<code>rights = build(i+1, end)</code></td></tr>
    <tr><td><code>trees</code></td><td>list&lt;TreeNode&gt;</td><td><b>定义</b>：区间 <code>[start,end]</code> 上所有合法 BST 的根集合<br><b>维护</b>：对每个根 <code>i</code>，将 <code>lefts</code> 与 <code>rights</code> 做笛卡尔积，新建 <code>TreeNode(i, l, r)</code><br><b>更新</b>：双重循环拼接后返回；顶层即为 <code>generateTrees</code> 的答案</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力想法：枚举所有 <code>n</code> 个节点的二叉树形态，再检查是否 BST 且节点值为 <code>1..n</code>——思路对，但形态数是指数级，<code>n=8</code> 也会爆炸。</p>
<p class="thinking-step">2. 重复在哪里？很多形态在「根选错」后仍会继续枚举左右子树，而 BST 要求左子树全部小于根、右子树全部大于根，值域天然被切开。</p>
<p class="thinking-step">3. 关键转化：在闭区间 <code>[start,end]</code> 上选根 <code>i</code>，则左子树只能从 <code>[start,i-1]</code> 生成、右子树只能从 <code>[i+1,end]</code> 生成——子问题与父问题同构，用递归（或记忆化）即可。</p>
<p class="thinking-step">4. 空子树也要占位：当 <code>start &gt; end</code> 时返回 <code>[None]</code>，否则无法把「只有左子树」或「只有右子树」的情况拼进答案（例如 <code>n=3</code> 时根为 1 的树）。</p>
<p class="thinking-step">5. 手推 <code>n=3</code>：根为 2 时左只有 <code>{1}</code>、右只有 <code>{3}</code>，得到唯一树 <code>2,1,3</code>；根为 1 时要枚举左空 × 右 <code>[2,3]</code> 的两种 BST，共凑出 5 棵，与卡特兰数一致。</p>""",
        "code_steps": """<p class="code-step">1. 定义 <code>build(start, end)</code>：若 <code>start &gt; end</code>，返回 <code>[None]</code>（空子树占位）</p>
<p class="code-step">2. 初始化 <code>trees = []</code>，对 <code>i</code> 从 <code>start</code> 到 <code>end</code> 枚举根节点值</p>
<p class="code-step">3. <code>lefts = build(start, i-1)</code>，<code>rights = build(i+1, end)</code></p>
<p class="code-step">4. 双重循环：对每个 <code>l in lefts</code>、<code>r in rights</code>，<code>trees.append(TreeNode(i, l, r))</code></p>
<p class="code-step">5. 返回 <code>trees</code>；<code>generateTrees(n)</code> 调用 <code>build(1, n)</code>（<code>n==0</code> 时可返回 <code>[]</code>，本题 <code>n≥1</code>）</p>""",
        "code_python": """# Definition for a binary tree node.
# class TreeNode:
#     def __init__(self, val=0, left=None, right=None):
#         self.val = val
#         self.left = left
#         self.right = right
class Solution:
    def generateTrees(self, n: int) -> list[TreeNode | None]:
        def build(start: int, end: int) -> list[TreeNode | None]:
            if start > end:
                return [None]
            trees: list[TreeNode | None] = []
            for i in range(start, end + 1):
                lefts = build(start, i - 1)
                rights = build(i + 1, end)
                for left in lefts:
                    for right in rights:
                        trees.append(TreeNode(i, left, right))
            return trees

        if n == 0:
            return []
        return build(1, n)""",
        "code_cpp": """/**
 * Definition for a binary tree node.
 * struct TreeNode {
 *     int val;
 *     TreeNode *left;
 *     TreeNode *right;
 *     TreeNode() : val(0), left(nullptr), right(nullptr) {}
 *     TreeNode(int x) : val(x), left(nullptr), right(nullptr) {}
 *     TreeNode(int x, TreeNode *left, TreeNode *right)
 *         : val(x), left(left), right(right) {}
 * };
 */
class Solution {
public:
    vector<TreeNode*> generateTrees(int n) {
        if (n == 0) return {};
        return build(1, n);
    }

private:
    vector<TreeNode*> build(int start, int end) {
        vector<TreeNode*> trees;
        if (start > end) {
            trees.push_back(nullptr);
            return trees;
        }
        for (int i = start; i <= end; ++i) {
            auto lefts = build(start, i - 1);
            auto rights = build(i + 1, end);
            for (TreeNode* left : lefts) {
                for (TreeNode* right : rights) {
                    trees.push_back(new TreeNode(i, left, right));
                }
            }
        }
        return trees;
    }
};
// 时间：与输出树棵数同阶；空间 O(n) 递归栈""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 空区间返回空列表 <code>[]</code>：拼接时内层循环不会执行，会丢掉「只有左子树或只有右子树」的合法 BST；必须返回 <code>[nullptr]</code> / <code>[None]</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 根值写错：节点值就是枚举的 <code>i</code>（在 <code>1..n</code> 内），不要另建映射数组；区间 <code>[start,end]</code> 已经保证值互异且有序。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 误以为要先算 #96「不同 BST 的个数」再构造：本题要<strong>输出所有树</strong>，必须做左右子树列表的笛卡尔积拼接，不能只计数。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单节点</div>
    <code>n = 1 → 一棵只有根 1 的树</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：两节点</div>
    <code>n = 2 → 2 棵：根 1（右子 2）或根 2（左子 1）</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：卡特兰数</div>
    <code>n = 3 → 5 棵</code>（与示例 1 一致，可用纸笔核对根 1/2/3 三种分支）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：最大 n</div>
    <code>n = 8</code>（提示上限），树棵数为卡特兰数 C<sub>8</sub>=1430，注意输出体积而非算法常数
</div>""",
    },

    "unique-binary-search-trees": {
        "type": "一维DP",
        "difficulty": "中等",
        "frontend_id": "96",
        "title": "不同的二叉搜索树",
        "time_complexity": "O(n²)（外层 <code>i=1..n</code>，内层枚举根 <code>j</code>）",
        "space_complexity": "O(n)（一维 <code>dp</code> 数组；卡特兰数递推）",
        "description": """<p>给你一个整数 <code>n</code>，求恰由 <code>n</code> 个节点组成且节点值从 <code>1</code> 到 <code>n</code> 互不相同的 <strong>二叉搜索树</strong> 有多少种？返回满足题意的二叉搜索树的种数。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：n = 3</div>
    <div class="example-output">输出：5</div>
    <div class="example-explain">节点值为 1、2、3 时，结构不同的 BST 共 5 棵（卡特兰数 C<sub>3</sub>=5），与 #95「生成所有树」的棵数一致。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：n = 1</div>
    <div class="example-output">输出：1</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>dp[i]</code></td><td>int</td><td><b>定义</b>：用连续节点值 <code>1..i</code>（共 <code>i</code> 个节点）能构成的不同 BST 的<strong>结构种数</strong><br><b>维护</b>：<code>dp[0]=1</code> 表示空树一种「占位」；对规模 <code>i</code>，枚举根 <code>j∈[1,i]</code>，左子树规模 <code>j-1</code>、右子树规模 <code>i-j</code>，BST 性质保证左右子树值域不交叉<br><b>更新</b>：<code>dp[i] += dp[j-1] * dp[i-j]</code>；答案为 <code>dp[n]</code></td></tr>
    <tr><td><code>j</code></td><td>int</td><td><b>定义</b>：当前规模 <code>i</code> 下，作为 BST 根节点的值（也是第 <code>j</code> 个最小值）<br><b>维护</b>：根固定后，左子树只能从更小的 <code>j-1</code> 个值生成、右子树从更大的 <code>i-j</code> 个值生成，与子问题 <code>dp[·]</code> 同构<br><b>更新</b>：<code>for j in range(1, i+1)</code> 累加左右方案数的乘积</td></tr>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：外层 DP 的规模，从 1 推到 <code>n</code><br><b>维护</b>：计算 <code>dp[i]</code> 时，所有 <code>dp[0]..dp[i-1]</code> 必须已就绪<br><b>更新</b>：<code>for i in range(1, n+1)</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力想法：像 #95 那样递归生成每一棵 BST 再数个数——思路正确，但只需求个数、不必建树，枚举再计数会多做大量重复子问题。</p>
<p class="thinking-step">2. 重复在哪里？「区间 <code>[1..k]</code> 上有多少种 BST」只与 <code>k</code> 有关，与具体节点标签无关；选根 <code>j</code> 后，左、右子树的规模分别是 <code>j-1</code> 与 <code>i-j</code>，与父问题同形。</p>
<p class="thinking-step">3. 关键转化：设 <code>G(i)</code> 为 <code>i</code> 个连续值能形成的 BST 种数。枚举根 <code>j</code>，左子树有 <code>G(j-1)</code> 种、右子树有 <code>G(i-j)</code> 种，互独立相乘：<code>G(i) = Σ<sub>j=1..i</sub> G(j-1)·G(i-j)</code>，<code>G(0)=1</code>。这就是卡特兰数的递推。</p>
<p class="thinking-step">4. 手推 <code>n=3</code>：<code>G(0)=1</code>；<code>G(1)=1</code>；<code>G(2)=G(0)G(1)+G(1)G(0)=2</code>；<code>G(3)=G(0)G(2)+G(1)G(1)+G(2)G(0)=2+1+2=5</code>，与示例一致。</p>
<p class="thinking-step">5. 与 #95 的关系：#95 要对左右子树列表做笛卡尔积<strong>构造</strong>树；本题只需把同一分解下的方案数<strong>相乘再求和</strong>，是 #95 子问题的计数版 DP。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>n==0</code>（部分接口），可返回 0；本题 <code>n≥1</code></p>
<p class="code-step">2. 创建长度 <code>n+1</code> 的 <code>dp</code>，令 <code>dp[0]=1</code></p>
<p class="code-step">3. 对 <code>i</code> 从 1 到 <code>n</code>，令 <code>dp[i]=0</code></p>
<p class="code-step">4. 对 <code>j</code> 从 1 到 <code>i</code>：<code>dp[i] += dp[j-1] * dp[i-j]</code></p>
<p class="code-step">5. 返回 <code>dp[n]</code></p>""",
        "code_python": """class Solution:
    def numTrees(self, n: int) -> int:
        dp = [0] * (n + 1)
        dp[0] = 1
        for i in range(1, n + 1):
            for j in range(1, i + 1):
                dp[i] += dp[j - 1] * dp[i - j]
        return dp[n]""",
        "code_cpp": """class Solution {
public:
    int numTrees(int n) {
        vector<long long> dp(n + 1, 0);
        dp[0] = 1;
        for (int i = 1; i <= n; ++i) {
            for (int j = 1; j <= i; ++j) {
                dp[i] += dp[j - 1] * dp[i - j];
            }
        }
        return (int)dp[n];
    }
};
// 时间 O(n²)，空间 O(n)；n≤19 时卡特兰数在 int 范围内""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记 <code>dp[0]=1</code>：空子树在乘法里要当作「一种方案」，否则 <code>j=1</code> 或 <code>j=i</code> 的「只有一侧非空」会算成 0。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 与 #95 混淆：本题只计数，不要 <code>TreeNode</code> 与笛卡尔积；转移公式相同，实现差一个「乘积 vs 拼树」。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 内层循环上界：根 <code>j</code> 必须取遍 <code>1..i</code>，漏掉任一根都会少计；左右规模是 <code>j-1</code> 与 <code>i-j</code>，不要写成 <code>j</code> 与 <code>i-j-1</code>。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单节点</div>
    <code>n = 1 → 1</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：两节点</div>
    <code>n = 2 → 2</code>（根 1 或根 2 各一种结构）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：卡特兰数</div>
    <code>n = 3 → 5</code>（与示例 1、#95 输出棵数一致）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：上限</div>
    <code>n = 19</code>（提示上限），<code>dp[19]</code> 仍在 32 位 int 内，无需大数
</div>""",
    },

    "unique-paths": {
        "type": "二维DP",
        "difficulty": "中等",
        "frontend_id": "62",
        "title": "不同路径",
        "time_complexity": "O(m × n)",
        "space_complexity": "O(n)（滚动数组）",
        "description": """<p>一个机器人位于一个 <code>m x n</code> 网格的左上角（起始点标记为「Start」）。</p>
<p>机器人每次只能向下或者向右移动一步。机器人试图达到网格的右下角（标记为「Finish」）。</p>
<p>问总共有多少条不同的路径？</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：m = 3, n = 7</div>
    <div class="example-output">输出：28</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：m = 3, n = 2</div>
    <div class="example-output">输出：3</div>
    <div class="example-explain">从左上角开始，总共有 3 条路径可以到达右下角：右→下→下、下→下→右、下→右→下。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：m = 3, n = 3</div>
    <div class="example-output">输出：6</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>dp[i][j]</code></td><td>int[][]</td><td><b>定义</b>：从左上角 <code>(0,0)</code> 走到格子 <code>(i,j)</code> 的不同路径条数<br><b>维护</b>：每个格子只能从上方或左方来，故 <code>dp[i][j] = dp[i-1][j] + dp[i][j-1]</code><br><b>更新</b>：按行优先双重循环，<code>i</code> 从 0 到 <code>m-1</code>、<code>j</code> 从 0 到 <code>n-1</code> 递增填表</td></tr>
    <tr><td><code>dp[0][*]</code> / <code>dp[*][0]</code></td><td>int</td><td><b>定义</b>：第一行、第一列格子的路径数边界<br><b>维护</b>：起点到同行/同列任意格只能一直向右或一直向下，每条路径唯一<br><b>更新</b>：全部初始化为 1；若 <code>i==0</code> 或 <code>j==0</code> 时直接设 <code>dp[i][j]=1</code>，无需递推</td></tr>
    <tr><td><code>prev</code> / <code>cur</code></td><td>int[]</td><td><b>定义</b>：空间优化时的一维滚动数组，<code>cur[j]</code> 表示当前行第 <code>j</code> 列的路径数<br><b>维护</b>：每算完一行，<code>prev = cur</code> 作为下一行的「上方」来源<br><b>更新</b>：<code>cur[j] = prev[j] + cur[j-1]</code>（上方 + 左方），首列 <code>cur[0]=1</code></td></tr>
    <tr><td><code>m, n</code></td><td>int</td><td><b>定义</b>：网格的行数与列数<br><b>维护</b>：只读输入，决定 DP 表规模和最终答案位置 <code>dp[m-1][n-1]</code><br><b>更新</b>：范围 <code>1 ≤ m,n ≤ 100</code>，答案不超过 <code>2×10⁹</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：从起点 DFS/BFS 枚举所有「只向右或向下」的路径，每走到右下角计数 +1——正确但指数级，<code>m,n</code> 可达 100 会超时。</p>
<p class="thinking-step">2. 重复在哪里？到达 <code>(i,j)</code> 的路径，最后一步要么从 <code>(i-1,j)</code> 来，要么从 <code>(i,j-1)</code> 来；两种来源的路径条数互不相交，可以相加——典型的最优子结构。</p>
<p class="thinking-step">3. 子问题定义：设 <code>dp[i][j]</code> = 到 <code>(i,j)</code> 的路径数。递推 <code>dp[i][j] = dp[i-1][j] + dp[i][j-1]</code>；边界第一行/列全为 1（只能一直走一个方向）。</p>
<p class="thinking-step">4. 手推 <code>m=3, n=2</code>：DP 表为 [[1,1],[1,2],[1,3]]，右下角 <code>dp[2][1]=3</code>，与示例 2 一致。</p>
<p class="thinking-step">5. 组合数学视角：总共走 <code>m+n-2</code> 步，其中 <code>m-1</code> 步向下，答案为 <code>C(m+n-2, m-1)</code>；但 DP 思路更通用（#63 有障碍物时组合公式不好直接套）。</p>""",
        "code_steps": """<p class="code-step">1. 创建 <code>dp[m][n]</code>，第一行、第一列全部填 1</p>
<p class="code-step">2. 双重循环 <code>i</code> 从 1 到 <code>m-1</code>，<code>j</code> 从 1 到 <code>n-1</code></p>
<p class="code-step">3. <code>dp[i][j] = dp[i-1][j] + dp[i][j-1]</code></p>
<p class="code-step">4. 返回 <code>dp[m-1][n-1]</code></p>
<p class="code-step">5. （可选）空间优化：用长度 <code>n</code> 的一维数组滚动，每行更新 <code>cur[j] = prev[j] + cur[j-1]</code></p>""",
        "code_python": """class Solution:
    def uniquePaths(self, m: int, n: int) -> int:
        # dp[j]：当前行第 j 列的路径数（滚动数组）
        dp = [1] * n
        for i in range(1, m):
            for j in range(1, n):
                dp[j] += dp[j - 1]  # 上方(prev[j]) + 左方(dp[j-1])
        return dp[n - 1]""",
        "code_cpp": """class Solution {
public:
    int uniquePaths(int m, int n) {
        vector<int> dp(n, 1);  // 第一行全为 1
        for (int i = 1; i < m; i++) {
            for (int j = 1; j < n; j++) {
                dp[j] += dp[j - 1];  // 上方 + 左方
            }
        }
        return dp[n - 1];
    }
};
// 时间 O(mn)，空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 边界未初始化：第一行、第一列的路径数都是 1，不是 0；若漏初始化，<code>dp[1][1]</code> 会从 0 递推出错。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 递推方向错误：必须从左到右、从上到下填表，保证 <code>dp[i-1][j]</code> 和 <code>dp[i][j-1]</code> 已算好；倒序遍历会得到错误答案。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 滚动数组时覆盖顺序：内层 <code>j</code> 必须从 1 到 <code>n-1</code> 递增，<code>dp[j] += dp[j-1]</code> 中的 <code>dp[j-1]</code> 是本行左邻（已更新），<code>dp[j]</code> 更新前保存的是上一行同列值。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单行</div>
    <code>m = 1, n = 5 → 1</code>（只能一直向右，唯一路径）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单列</div>
    <code>m = 5, n = 1 → 1</code>（只能一直向下，唯一路径）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：最小网格</div>
    <code>m = 1, n = 1 → 1</code>（起点即终点）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：正方形</div>
    <code>m = 3, n = 3 → 6</code>（对称情形，验证递推正确性）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：扁长网格</div>
    <code>m = 3, n = 7 → 28</code>（示例 1，路径数 = C(8,2) = 28）
</div>""",
    },

    "unique-paths-ii": {
        "type": "二维DP",
        "difficulty": "中等",
        "frontend_id": "63",
        "title": "不同路径 II",
        "time_complexity": "O(m × n)",
        "space_complexity": "O(n)（滚动数组）",
        "description": """<p>给定一个 <code>m x n</code> 的整数数组 <code>grid</code>。一个机器人初始位于 <strong>左上角</strong>（即 <code>grid[0][0]</code>）。机器人尝试移动到 <strong>右下角</strong>（即 <code>grid[m - 1][n - 1]</code>）。机器人每次只能向下或者向右移动一步。</p>
<p>网格中的障碍物和空位置分别用 <code>1</code> 和 <code>0</code> 来表示。机器人的移动路径中不能包含 <strong>任何</strong> 有障碍物的方格。</p>
<p>返回机器人能够到达右下角的不同路径数量。</p>
<p>测试用例保证答案小于等于 <code>2 × 10<sup>9</sup></code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：obstacleGrid = [[0,0,0],[0,1,0],[0,0,0]]</div>
    <div class="example-output">输出：2</div>
    <div class="example-explain">3×3 网格正中间有障碍物。从左上角到右下角共 2 条路径：右→右→下→下、下→下→右→右。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：obstacleGrid = [[0,1],[0,0]]</div>
    <div class="example-output">输出：1</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>dp[i][j]</code></td><td>int[][]</td><td><b>定义</b>：从左上角 <code>(0,0)</code> 走到格子 <code>(i,j)</code> 且路径不经过障碍的不同路径条数<br><b>维护</b>：若 <code>grid[i][j]==1</code> 则 <code>dp[i][j]=0</code>；否则 <code>dp[i][j]=dp[i-1][j]+dp[i][j-1]</code><br><b>更新</b>：按行优先双重循环，<code>i</code> 从 0 到 <code>m-1</code>、<code>j</code> 从 0 到 <code>n-1</code> 递增填表</td></tr>
    <tr><td><code>grid[i][j]</code></td><td>int</td><td><b>定义</b>：格子状态，<code>0</code> 可通行、<code>1</code> 为障碍物<br><b>维护</b>：只读输入，决定当前格子能否作为路径终点<br><b>更新</b>：遇到 <code>1</code> 时直接将 <code>dp[i][j]</code> 置 0，不再累加上方/左方</td></tr>
    <tr><td><code>dp[0][*]</code> / <code>dp[*][0]</code></td><td>int</td><td><b>定义</b>：第一行、第一列格子的路径数边界<br><b>维护</b>：从起点沿同行/同列只能一直向右或向下；途中遇障碍则该格及之后同向格子均为 0<br><b>更新</b>：<code>dp[0][0]=1</code>（若起点非障碍）；<code>i==0</code> 时 <code>dp[0][j]=dp[0][j-1]</code>（遇障为 0）；<code>j==0</code> 时 <code>dp[i][0]=dp[i-1][0]</code></td></tr>
    <tr><td><code>prev</code> / <code>cur</code></td><td>int[]</td><td><b>定义</b>：空间优化时的一维滚动数组，<code>cur[j]</code> 表示当前行第 <code>j</code> 列的路径数<br><b>维护</b>：每算完一行，<code>prev = cur</code> 作为下一行的「上方」来源<br><b>更新</b>：障碍格 <code>cur[j]=0</code>；否则 <code>cur[j] += prev[j]</code>（左方已在上一轮循环累加）</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：DFS/BFS 枚举所有「只向右或向下」的路径，跳过障碍格，每走到右下角计数 +1——正确但指数级，<code>m,n</code> 可达 100 会超时。</p>
<p class="thinking-step">2. 重复在哪里？到达 <code>(i,j)</code> 的路径，最后一步要么从 <code>(i-1,j)</code> 来，要么从 <code>(i,j-1)</code> 来——与 #62 相同的最优子结构；但障碍格不能站脚，到达它的路径数为 0。</p>
<p class="thinking-step">3. 子问题定义：设 <code>dp[i][j]</code> = 到 <code>(i,j)</code> 的路径数。若 <code>grid[i][j]==1</code>，<code>dp[i][j]=0</code>；否则 <code>dp[i][j]=dp[i-1][j]+dp[i][j-1]</code>。边界：第一行/列只能从起点单向延伸，遇障碍则后续同向格子全为 0。</p>
<p class="thinking-step">4. 手推示例 1：中间 <code>(1,1)</code> 为障碍 <code>dp[1][1]=0</code>，<code>dp[2][2]=dp[1][2]+dp[2][1]=1+1=2</code>，与输出一致。</p>
<p class="thinking-step">5. 特判起点：若 <code>grid[0][0]==1</code>，机器人无法出发，直接返回 0——这是 #62 没有的额外边界。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>grid[0][0]==1</code>，返回 0</p>
<p class="code-step">2. 创建 <code>dp[n]</code> 滚动数组，<code>dp[0]=1</code>，按行遍历 <code>i</code> 从 0 到 <code>m-1</code></p>
<p class="code-step">3. 内层 <code>j</code> 从 0 到 <code>n-1</code>：若 <code>grid[i][j]==1</code>，设 <code>dp[j]=0</code>；否则若 <code>j>0</code>，<code>dp[j]+=dp[j-1]</code>（上方值已在 <code>dp[j]</code> 中）</p>
<p class="code-step">4. 返回 <code>dp[n-1]</code></p>
<p class="code-step">5. 二维写法：双重循环填 <code>dp[i][j]</code>，边界行/列单独处理「遇障截断」逻辑</p>""",
        "code_python": """class Solution:
    def uniquePathsWithObstacles(self, obstacleGrid: List[List[int]]) -> int:
        if obstacleGrid[0][0] == 1:
            return 0
        m, n = len(obstacleGrid), len(obstacleGrid[0])
        dp = [0] * n
        dp[0] = 1
        for i in range(m):
            for j in range(n):
                if obstacleGrid[i][j] == 1:
                    dp[j] = 0
                elif j > 0:
                    dp[j] += dp[j - 1]  # 上方(旧dp[j]) + 左方(dp[j-1])
        return dp[n - 1]""",
        "code_cpp": """class Solution {
public:
    int uniquePathsWithObstacles(vector<vector<int>>& obstacleGrid) {
        if (obstacleGrid[0][0] == 1) return 0;
        int m = obstacleGrid.size(), n = obstacleGrid[0].size();
        vector<int> dp(n, 0);
        dp[0] = 1;
        for (int i = 0; i < m; i++) {
            for (int j = 0; j < n; j++) {
                if (obstacleGrid[i][j] == 1) {
                    dp[j] = 0;
                } else if (j > 0) {
                    dp[j] += dp[j - 1];  // 上方 + 左方
                }
            }
        }
        return dp[n - 1];
    }
};
// 时间 O(mn)，空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 起点有障碍未特判：<code>grid[0][0]==1</code> 时应返回 0，否则 <code>dp[0][0]</code> 会被错误地当作 1。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 障碍格仍做递推：遇到 <code>grid[i][j]==1</code> 必须将 <code>dp[i][j]</code> 置 0，不能累加上方/左方，否则会把「经过障碍」的路径计入。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 第一行/列边界照抄 #62 全填 1：有障碍时同向后续格子应为 0（路径被截断），需用 <code>dp[0][j]=dp[0][j-1]</code> 而非固定 1。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：起点即障碍</div>
    <code>[[1,0],[0,0]] → 0</code>（机器人无法出发）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：终点有障碍</div>
    <code>[[0,0],[0,1]] → 0</code>（无法到达终点格）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：无障碍</div>
    <code>[[0,0],[0,0]] → 2</code>（退化为 #62 的 2×2 网格）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：单行遇障截断</div>
    <code>[[0,1,0,0]] → 0</code>（障碍阻断向右延伸，无法到达最右格）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：仅一条通路</div>
    <code>[[0,1],[0,0]] → 1</code>（示例 2，必须绕开第一行障碍）
</div>""",
    },
    "minimum-path-sum": {
        "type": "二维DP",
        "difficulty": "中等",
        "frontend_id": "64",
        "title": "最小路径和",
        "time_complexity": "O(m × n)",
        "space_complexity": "O(n)（滚动数组）",
        "description": """<p>给定一个包含非负整数的 <code>m x n</code> 网格 <code>grid</code>，请找出一条从左上角到右下角的路径，使得路径上的数字总和为最小。</p>
<p><strong>说明：</strong>每次只能向下或者向右移动一步。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：grid = [[1,3,1],[1,5,1],[4,2,1]]</div>
    <div class="example-output">输出：7</div>
    <div class="example-explain">路径 1→3→1→1→1 的总和最小，为 7。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：grid = [[1,2,3],[4,5,6]]</div>
    <div class="example-output">输出：12</div>
    <div class="example-explain">路径 1→2→3→6，总和 12。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>dp[i][j]</code></td><td>int[][]</td><td><b>定义</b>：从左上角 <code>(0,0)</code> 走到 <code>(i,j)</code> 且路径数字总和的最小值<br><b>维护</b>：<code>dp[i][j] = grid[i][j] + min(dp[i-1][j], dp[i][j-1])</code>（第一行/列只有单一来源）<br><b>更新</b>：按行优先双重循环，<code>i</code> 从 0 到 <code>m-1</code>、<code>j</code> 从 0 到 <code>n-1</code> 递增填表</td></tr>
    <tr><td><code>grid[i][j]</code></td><td>int</td><td><b>定义</b>：格子代价，路径经过该格时必须累加此值<br><b>维护</b>：只读输入，作为递推的「当前步花费」<br><b>更新</b>：每次计算 <code>dp[i][j]</code> 时加上 <code>grid[i][j]</code></td></tr>
    <tr><td><code>dp[0][*]</code> / <code>dp[*][0]</code></td><td>int</td><td><b>定义</b>：第一行、第一列格子的最小路径和边界<br><b>维护</b>：从起点只能一直向右或向下延伸，无分支可选<br><b>更新</b>：<code>dp[0][0]=grid[0][0]</code>；<code>dp[0][j]=dp[0][j-1]+grid[0][j]</code>；<code>dp[i][0]=dp[i-1][0]+grid[i][0]</code></td></tr>
    <tr><td><code>dp[j]</code>（滚动）</td><td>int[]</td><td><b>定义</b>：空间优化时的一维数组，<code>dp[j]</code> 表示当前行第 <code>j</code> 列的最小路径和<br><b>维护</b>：遍历每行时，<code>dp[j]</code> 先代表「来自上方」的值，再与左方取 min 并加当前格代价<br><b>更新</b>：<code>dp[j] = grid[i][j] + (j>0 ? min(dp[j], dp[j-1]) : dp[j])</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：DFS/BFS 枚举所有「只向右或向下」的路径，每条路径累加格子数字求和，取最小——正确但指数级，<code>m,n</code> 可达 200 会超时。</p>
<p class="thinking-step">2. 重复在哪里？到达 <code>(i,j)</code> 的最优路径，最后一步要么从 <code>(i-1,j)</code> 来，要么从 <code>(i,j-1)</code> 来——与 #62、#63 相同的网格 DP 结构，但子问题从「计数」变成「求最小和」。</p>
<p class="thinking-step">3. 子问题定义：设 <code>dp[i][j]</code> = 到 <code>(i,j)</code> 的最小路径和。则 <code>dp[i][j] = grid[i][j] + min(dp[i-1][j], dp[i][j-1])</code>。边界：第一行只能从左边来，第一列只能从上边来。</p>
<p class="thinking-step">4. 手推示例 1：<code>dp[2][2]=grid[2][2]+min(dp[1][2],dp[2][1])=1+min(7,7)=7</code>，与输出一致。</p>
<p class="thinking-step">5. 可原地修改 <code>grid</code> 当 DP 表（题目允许修改输入时），或保留一维滚动数组将空间压到 <code>O(n)</code>。</p>""",
        "code_steps": """<p class="code-step">1. 取 <code>m, n</code>；可直接在 <code>grid</code> 上原地 DP，或新建 <code>dp[n]</code> 滚动数组</p>
<p class="code-step">2. 初始化第一行：从左到右累加 <code>grid[0][j] += grid[0][j-1]</code></p>
<p class="code-step">3. 从第 2 行起遍历 <code>i</code>：先处理第一列 <code>grid[i][0] += grid[i-1][0]</code></p>
<p class="code-step">4. 内层 <code>j</code> 从 1 到 <code>n-1</code>：<code>grid[i][j] += min(grid[i-1][j], grid[i][j-1])</code></p>
<p class="code-step">5. 返回 <code>grid[m-1][n-1]</code>（或滚动数组的 <code>dp[n-1]</code>）</p>""",
        "code_python": """class Solution:
    def minPathSum(self, grid: List[List[int]]) -> int:
        m, n = len(grid), len(grid[0])
        for j in range(1, n):
            grid[0][j] += grid[0][j - 1]
        for i in range(1, m):
            grid[i][0] += grid[i - 1][0]
            for j in range(1, n):
                grid[i][j] += min(grid[i - 1][j], grid[i][j - 1])
        return grid[m - 1][n - 1]""",
        "code_cpp": """class Solution {
public:
    int minPathSum(vector<vector<int>>& grid) {
        int m = grid.size(), n = grid[0].size();
        for (int j = 1; j < n; j++)
            grid[0][j] += grid[0][j - 1];
        for (int i = 1; i < m; i++) {
            grid[i][0] += grid[i - 1][0];
            for (int j = 1; j < n; j++)
                grid[i][j] += min(grid[i - 1][j], grid[i][j - 1]);
        }
        return grid[m - 1][n - 1];
    }
};
// 时间 O(mn)，空间 O(1)（原地修改 grid）""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 边界行/列未单独处理：第一行只能从左累加、第一列只能从上累加，不能直接套 <code>min(上,左)</code>，否则 <code>dp[0][0]</code> 会被错误地加两次。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 与 #62 混淆用加法计数：本题是「最小和」，递推是 <code>grid[i][j] + min(...)</code>，不是路径条数相加。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 滚动数组方向搞反：按行滚动时 <code>dp[j]</code> 更新前保存的是「上方」，更新后与 <code>dp[j-1]</code>（左方）取 min，顺序不能颠倒。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：1×1 网格</div>
    <code>[[5]] → 5</code>（起点即终点，无移动）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单行</div>
    <code>[[1,2,3]] → 6</code>（只能一直向右）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：单列</div>
    <code>[[1],[2],[3]] → 6</code>（只能一直向下）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：全零代价</div>
    <code>[[0,0],[0,0]] → 0</code>（任意路径和均为 0）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：大数累加</div>
    <code>[[200,200],[200,200]] → 800</code>（验证 int 范围内不溢出，本题代价 ≤200、路径 ≤400 格）
</div>""",
    },

    "valid-number": {
        "type": "字符串模拟",
        "difficulty": "困难",
        "frontend_id": "65",
        "title": "有效数字",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>给定一个字符串 <code>s</code>，返回 <code>s</code> 是否是一个<strong>有效数字</strong>。</p>
<p>例如，下面的都是有效数字：<code>"2"</code>、<code>"0089"</code>、<code>"-0.1"</code>、<code>"+3.14"</code>、<code>"4."</code>、<code>"-.9"</code>、<code>"2e10"</code>、<code>"-90E3"</code>、<code>"3e+7"</code>、<code>"+6e-1"</code>、<code>"53.5e93"</code>、<code>"-123.456e789"</code>，而接下来的不是：<code>"abc"</code>、<code>"1a"</code>、<code>"1e"</code>、<code>"e3"</code>、<code>"99e2.5"</code>、<code>"--6"</code>、<code>"-+3"</code>、<code>"95a54e53"</code>。</p>
<p>有效数字可由「整数 + 可选指数」或「小数 + 可选指数」构成；指数部分为 <code>e</code>/<code>E</code> 后跟整数。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：s = "0"</div>
    <div class="example-output">输出：true</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：s = "e"</div>
    <div class="example-output">输出：false</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：s = "."</div>
    <div class="example-output">输出：false</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>state</code></td><td>int</td><td><b>定义</b>：当前解析所处的 DFA 状态（0 起始 → 1 已见符号 → 2 整数 → 3 仅小数点 → 4 小数 → 5 已见 e → 6 指数符号 → 7 指数整数）<br><b>维护</b>：每读一个字符，按转移表查下一状态；非法转移置 <code>-1</code><br><b>更新</b>：遍历完整个字符串后，<code>state ∈ {2, 4, 7}</code> 才为有效数字</td></tr>
    <tr><td><code>TRANS[state]</code></td><td>dict</td><td><b>定义</b>：状态转移表，键为字符类别（<code>sign</code>/<code>digit</code>/<code>dot</code>/<code>e</code>）<br><b>维护</b>：编码题目规则——如状态 2 可读数字/小数点/指数，状态 3 只能接数字（<code>".5"</code> 型）<br><b>更新</b>：只读常量，不随输入改变；当前字符映射到类别后查表得下一 <code>state</code></td></tr>
    <tr><td><code>c</code></td><td>char</td><td><b>定义</b>：当前扫描的字符<br><b>维护</b>：按 <code>+-</code>、<code>eE</code>、<code>.</code>、数字四类分发到转移键<br><b>更新</b>：从左到右逐字符处理，遇未知字符直接返回 false</td></tr>
    <tr><td><code>VALID</code></td><td>set</td><td><b>定义</b>：合法终态集合 <code>{2, 4, 7}</code>（纯整数、小数、带指数）<br><b>维护</b>：状态 1/3/5/6 不能作为结尾——如 <code>"+"</code>、<code>"."</code>、<code>"1e"</code>、<code>"1e+"</code> 均非法<br><b>更新</b>：遍历结束后用 <code>state in VALID</code> 判定</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：用正则或语言内置解析（如 Python <code>float(s)</code>）——面试/竞赛通常不允许，且手写正则极易漏边界（如 <code>"4."</code>、<code>"-.9"</code>）。</p>
<p class="thinking-step">2. 重复在哪里？每读一个字符，「当前已读前缀是否仍可能是有效数字的一部分」只取决于当前所处阶段（有没有符号、整数、小数点、指数等），与更早细节无关——适合有限状态机。</p>
<p class="thinking-step">3. 拆成 8 个状态：起始(0) → 可选符号(1) → 整数(2) → 仅点(3) → 小数(4) → 指数 e(5) → 指数符号(6) → 指数整数(7)。合法结尾必须是 2、4 或 7（至少读过一位数字）。</p>
<p class="thinking-step">4. 手推 <code>"-.9"</code>：'-' 0→1，'.' 1→3，'9' 3→4，结束 state=4 ∈ VALID → true。手推 <code>"1e"</code>：'1' 0→2，'e' 2→5，结束 state=5 ∉ VALID → false。</p>
<p class="thinking-step">5. 也可用 <code>seen_digit / seen_dot / seen_e</code> 三旗标逐字符模拟，但状态机转移表更不易漏 case；本题困难主要体现在边界枚举完整。</p>""",
        "code_steps": """<p class="code-step">1. 定义 8 行转移表 <code>TRANS</code> 与合法终态 <code>VALID = {2, 4, 7}</code></p>
<p class="code-step">2. <code>state = 0</code>，从左到右遍历 <code>s</code> 每个字符 <code>c</code></p>
<p class="code-step">3. 将 <code>c</code> 映射为类别：数字 → <code>digit</code>，<code>+-</code> → <code>sign</code>，<code>.</code> → <code>dot</code>，<code>eE</code> → <code>e</code>；未知字符返回 false</p>
<p class="code-step">4. <code>state = TRANS[state].get(类别, -1)</code>，若为 -1 说明非法转移，返回 false</p>
<p class="code-step">5. 遍历结束后返回 <code>state in VALID</code></p>""",
        "code_python": """class Solution:
    def isNumber(self, s: str) -> bool:
        # 状态: 0起始 1符号 2整数 3仅点 4小数 5指数e 6指数符号 7指数整数
        TRANS = [
            {'sign': 1, 'dot': 3, 'digit': 2},           # 0
            {'digit': 2, 'dot': 3},                       # 1
            {'digit': 2, 'dot': 4, 'e': 5},               # 2
            {'digit': 4},                                  # 3
            {'digit': 4, 'e': 5},                         # 4
            {'sign': 6, 'digit': 7},                       # 5
            {'digit': 7},                                  # 6
            {'digit': 7},                                  # 7
        ]
        VALID = {2, 4, 7}
        state = 0
        for c in s:
            if c.isdigit():
                kind = 'digit'
            elif c in '+-':
                kind = 'sign'
            elif c == '.':
                kind = 'dot'
            elif c in 'eE':
                kind = 'e'
            else:
                return False
            state = TRANS[state].get(kind, -1)
            if state == -1:
                return False
        return state in VALID""",
        "code_cpp": """class Solution {
public:
    bool isNumber(string s) {
        // 状态: 0起始 1符号 2整数 3仅点 4小数 5指数e 6指数符号 7指数整数
        vector<unordered_map<string, int>> trans = {
            {{"sign",1}, {"dot",3}, {"digit",2}},
            {{"digit",2}, {"dot",3}},
            {{"digit",2}, {"dot",4}, {"e",5}},
            {{"digit",4}},
            {{"digit",4}, {"e",5}},
            {{"sign",6}, {"digit",7}},
            {{"digit",7}},
            {{"digit",7}},
        };
        unordered_set<int> valid = {2, 4, 7};
        int state = 0;
        for (char c : s) {
            string kind;
            if (isdigit(c)) kind = "digit";
            else if (c == '+' || c == '-') kind = "sign";
            else if (c == '.') kind = "dot";
            else if (c == 'e' || c == 'E') kind = "e";
            else return false;
            auto it = trans[state].find(kind);
            if (it == trans[state].end()) return false;
            state = it->second;
        }
        return valid.count(state);
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 终态判断遗漏：仅 <code>"+"</code>、<code>"."</code>、<code>"1e"</code>、<code>"1e+"</code> 等中间态不能返回 true，必须 <code>state ∈ {2,4,7}</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 指数后不能再有小数点：<code>"99e2.5"</code> 在读到 <code>.</code> 时状态 7 无 <code>dot</code> 转移，应判 false。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 符号位置错误：<code>"--6"</code>、<code>"-+3"</code> 在状态 2 遇到第二个 <code>sign</code> 无转移；指数符号只能在状态 5 后出现，不能出现在整数中间。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单字符合法</div>
    <code>"0" → true</code>（示例 1，纯整数）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：仅指数符号</div>
    <code>"e" → false</code>（示例 2，无任何数字）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：仅小数点</div>
    <code>"." → false</code>（示例 3，点后无数字）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：点前无整数</div>
    <code>"-.9" → true</code>，<code>"+.5" → true</code>（符号后直接小数点再接数字）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：整数后单独小数点</div>
    <code>"4." → true</code>（状态 2 遇 <code>.</code> 进入 4，无需小数部分）
</div>
<div class="edge-case">
    <div class="edge-label">Case 6：指数缺整数</div>
    <code>"1e" → false</code>，<code>"1e+" → false</code>（指数部分必须有至少一位数字）
</div>""",
    },

    "plus-one": {
        "type": "数学模拟",
        "difficulty": "简单",
        "frontend_id": "66",
        "title": "加一",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)（原地修改）/ O(n)（全 9 需新数组）",
        "description": """<p>给定一个表示<strong>大整数</strong>的整数数组 <code>digits</code>，其中 <code>digits[i]</code> 是整数的第 <code>i</code> 位数字。这些数字按从左到右、从最高位到最低位排列。这个大整数不包含任何前导 <code>0</code>。</p>
<p>将大整数加 1，并返回结果的数字数组。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：digits = [1,2,3]</div>
    <div class="example-output">输出：[1,2,4]</div>
    <p>解释：123 + 1 = 124。</p>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：digits = [4,3,2,1]</div>
    <div class="example-output">输出：[4,3,2,2]</div>
    <p>解释：4321 + 1 = 4322。</p>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：digits = [9]</div>
    <div class="example-output">输出：[1,0]</div>
    <p>解释：9 + 1 = 10，位数变长，首位为 1。</p>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>carry</code></td><td>int</td><td><b>定义</b>：当前位加完后需要向高位传递的进位，本题初始为 1（表示「加一」）<br><b>维护</b>：某位处理完后，若该位和为 10 则 <code>carry=1</code> 否则 <code>carry=0</code><br><b>更新</b>：从最低位向高位扫描，每处理一位用新 <code>carry</code> 进入下一位；<code>carry==0</code> 时可提前结束</td></tr>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：当前处理的数位下标，从 <code>len(digits)-1</code> 向 0 递减<br><b>维护</b>：只访问尚未确定最终值的尾部数字<br><b>更新</b>：每轮 <code>i -= 1</code>，直到进位消尽或遍历完最高位</td></tr>
    <tr><td><code>digits[i]</code></td><td>int</td><td><b>定义</b>：大整数从高位到低位存储的每一位（0–9）<br><b>维护</b>：在 <code>carry&gt;0</code> 的区间内原地改写为 <code>(digits[i]+carry) % 10</code><br><b>更新</b>：若循环结束仍有 <code>carry==1</code>（全 9 进位），需新建长度为 <code>n+1</code> 的数组，首元素为 1</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：把数组拼成字符串或整数，加 1 再拆回数组——但长度可达 100，Python 大整数虽可行，C++ 会溢出，且没体现「按位进位」的模拟过程。</p>
<p class="thinking-step">2. 重复在哪里？人类做竖式加法也是从<strong>最低位</strong>开始，只有当前位是 9 且还要进位时才继续向左；一旦某位加完不进位，左边所有位都不变。</p>
<p class="thinking-step">3. 设 <code>carry=1</code>，从 <code>i=n-1</code> 往左：<code>sum = digits[i] + carry</code>，<code>digits[i] = sum % 10</code>，<code>carry = sum // 10</code>；若 <code>carry==0</code> 直接返回 <code>digits</code>。</p>
<p class="thinking-step">4. 若扫完全部位仍有 <code>carry==1</code>（如 <code>[9,9,9]+1</code>），位数加一，结果是 <code>[1,0,0,0]</code>，不能只在原数组上改——需要多一位。</p>
<p class="thinking-step">5. 平均情况只需改尾部少数位（如 <code>[1,2,3]</code> 只改最后一位），最坏 O(n) 当全是 9。</p>""",
        "code_steps": """<p class="code-step">1. <code>n = len(digits)</code>，<code>carry = 1</code></p>
<p class="code-step">2. <code>for i</code> 从 <code>n-1</code>  downto <code>0</code>：<code>carry += digits[i]</code>（或 <code>sum = digits[i]+carry</code>），<code>digits[i] = carry % 10</code>，<code>carry //= 10</code></p>
<p class="code-step">3. 若 <code>carry == 0</code>，返回当前 <code>digits</code>（左侧未动，已正确）</p>
<p class="code-step">4. 循环结束仍 <code>carry == 1</code>：返回 <code>[1] + [0]*n</code>（或 C++ 中 <code>vector</code> 前插 1）</p>""",
        "code_python": """class Solution:
    def plusOne(self, digits: List[int]) -> List[int]:
        carry = 1  # 表示要加的这一「1」
        for i in range(len(digits) - 1, -1, -1):
            carry += digits[i]
            digits[i] = carry % 10
            carry //= 10
            if carry == 0:
                return digits
        # 全是 9：999... + 1 → 1000...
        return [1] + [0] * len(digits)""",
        "code_cpp": """class Solution {
public:
    vector<int> plusOne(vector<int>& digits) {
        int carry = 1;
        for (int i = (int)digits.size() - 1; i >= 0; --i) {
            carry += digits[i];
            digits[i] = carry % 10;
            carry /= 10;
            if (carry == 0) return digits;
        }
        // 全是 9，最高位多一位
        vector<int> ans(digits.size() + 1, 0);
        ans[0] = 1;
        return ans;
    }
};
// 时间 O(n)，空间 O(1) 原地 / O(n) 全 9""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记全 9 进位：<code>[9] → [1,0]</code>、<code>[9,9] → [1,0,0]</code>，原数组长度不够，必须新建或前插 1。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 从高位往低位加会漏进位传播；必须<strong>从最低位（数组末尾）</strong>开始。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> <code>carry==0</code> 后仍继续改左边数字会破坏正确结果（如 <code>[1,2,3]</code> 改完末位后应立刻返回）。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：无进位传播</div>
    <code>[1,2,3] → [1,2,4]</code>（仅末位变化，循环一次后 carry=0）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：连续进位</div>
    <code>[1,9,9] → [2,0,0]</code>（末两位变 0，最高位加 1）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：单元素进位变长</div>
    <code>[9] → [1,0]</code>（示例 3）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：全 9</div>
    <code>[9,9,9,9] → [1,0,0,0,0]</code>（长度 +1）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：单元素无进位</div>
    <code>[8] → [9]</code>（一位数加一）
</div>""",
    },

    "add-binary": {
        "type": "数学模拟",
        "difficulty": "简单",
        "frontend_id": "67",
        "title": "二进制求和",
        "time_complexity": "O(max(m,n))",
        "space_complexity": "O(max(m,n))（结果字符串）",
        "description": """<p>给你两个二进制字符串 <code>a</code> 和 <code>b</code>，以二进制字符串的形式返回它们的和。</p>
<p>字符串仅由 <code>'0'</code> 或 <code>'1'</code> 组成；若不是 <code>\"0\"</code> 则不含前导零。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：a = \"11\", b = \"1\"</div>
    <div class="example-output">输出：\"100\"</div>
    <p>解释：3 + 1 = 4，二进制为 100。</p>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：a = \"1010\", b = \"1011\"</div>
    <div class="example-output">输出：\"10101\"</div>
    <p>解释：10 + 11 = 21，二进制为 10101。</p>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>carry</code></td><td>int</td><td><b>定义</b>：当前列相加后向更高位传递的进位，取值 0 或 1，初始为 0<br><b>维护</b>：每位处理完后，若 <code>bit_a + bit_b + carry &gt;= 2</code> 则 <code>carry=1</code> 否则 <code>carry=0</code><br><b>更新</b>：从两串末尾同步向左扫描，用新 <code>carry</code> 进入下一列；两串都扫完后若 <code>carry==1</code> 再补一位</td></tr>
    <tr><td><code>i</code> / <code>j</code></td><td>int</td><td><b>定义</b>：<code>a</code>、<code>b</code> 当前正在处理的字符下标，分别从 <code>len(a)-1</code>、<code>len(b)-1</code> 开始<br><b>维护</b>：某串已扫完时，该侧当前位视为 0（相当于前导补零对齐）<br><b>更新</b>：每轮若 <code>i&gt;=0</code> 则取 <code>a[i]</code> 并 <code>i-=1</code>，同理 <code>j</code></td></tr>
    <tr><td><code>ans</code>（或逆序收集）</td><td>str / list</td><td><b>定义</b>：从低位到高位依次得到的和位字符<br><b>维护</b>：每列的和位为 <code>(bit_a + bit_b + carry) % 2</code>，追加到结果尾部（或先 push 再最后反转）<br><b>更新</b>：循环结束后若仍有进位，再追加 <code>'1'</code>，最后反转得到最高位在左的字符串</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：把两个二进制串转成整数相加再转回二进制——Python 可用 <code>bin(int(a,2)+int(b,2))</code>，但长度可达 10<sup>4</sup>，且面试要的是「模拟竖式」过程。</p>
<p class="thinking-step">2. 重复在哪里？和十进制加法一样：从<strong>最低位（字符串末尾）</strong>对齐，每位只有 0/1，和为 0/1/2/3，当前位写下 <code>sum % 2</code>，进位 <code>sum // 2</code>。</p>
<p class="thinking-step">3. 两串长度不同（如 <code>\"11\" + \"1\"</code>）时，较短串左侧视为补 0，只需在指针走出边界后把该侧位当作 0。</p>
<p class="thinking-step">4. 两串都扫完若 <code>carry==1</code>（如 <code>\"1\"+\"1\"→\"10\"</code>），结果比较长串多一位，不能忘记最高位的 1。</p>
<p class="thinking-step">5. 从低位往高位收集字符，最后反转（或头插）才符合「无前导零」的输出习惯。</p>""",
        "code_steps": """<p class="code-step">1. <code>carry = 0</code>，<code>i = len(a)-1</code>，<code>j = len(b)-1</code>，用列表 <code>bits</code> 收集结果位</p>
<p class="code-step">2. 当 <code>i &gt;= 0</code> 或 <code>j &gt;= 0</code> 或 <code>carry</code>：取当前位 <code>da = int(a[i]) if i&gt;=0 else 0</code>，<code>db</code> 同理；<code>sum = da + db + carry</code></p>
<p class="code-step">3. <code>bits.append(str(sum % 2))</code>，<code>carry = sum // 2</code>，<code>i--</code>，<code>j--</code></p>
<p class="code-step">4. 将 <code>bits</code> 反转拼接为字符串返回（或循环中用 <code>result = str(sum%2) + result</code> 正序构建）</p>""",
        "code_python": """class Solution:
    def addBinary(self, a: str, b: str) -> str:
        i, j = len(a) - 1, len(b) - 1
        carry = 0
        bits = []
        while i >= 0 or j >= 0 or carry:
            da = int(a[i]) if i >= 0 else 0
            db = int(b[j]) if j >= 0 else 0
            s = da + db + carry
            bits.append(str(s % 2))
            carry = s // 2
            i -= 1
            j -= 1
        return "".join(reversed(bits))""",
        "code_cpp": """class Solution {
public:
    string addBinary(string a, string b) {
        int i = (int)a.size() - 1, j = (int)b.size() - 1;
        int carry = 0;
        string ans;
        while (i >= 0 || j >= 0 || carry) {
            int da = i >= 0 ? a[i--] - '0' : 0;
            int db = j >= 0 ? b[j--] - '0' : 0;
            int s = da + db + carry;
            ans.push_back(char('0' + s % 2));
            carry = s / 2;
        }
        reverse(ans.begin(), ans.end());
        return ans;
    }
};
// 时间 O(max(m,n))，空间 O(max(m,n))""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 从字符串<strong>头部</strong>开始加：低位在末尾，必须从 <code>len-1</code> 向 0 扫描。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记最终进位：<code>\"1\"+\"1\"</code> 循环结束后 <code>carry==1</code>，需再写入一位 <code>'1'</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> C++ 中 <code>char + char</code> 是 ASCII 相加，应写成 <code>a[i]-'0'</code> 得到 0/1。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：长度不等</div>
    <code>\"11\" + \"1\" → \"100\"</code>（较短串左侧补 0）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：等长全进位</div>
    <code>\"1111\" + \"1\" → \"10000\"</code>（结果位数 +1）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：单比特</div>
    <code>\"0\" + \"0\" → \"0\"</code>，<code>\"1\" + \"0\" → \"1\"</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：较长串</div>
    <code>\"1010\" + \"1011\" → \"10101\"</code>（示例 2）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：仅进位传播</div>
    <code>\"111\" + \"111\" → \"1110\"</code>（每位都产生进位）
</div>""",
    },

    "text-justification": {
        "type": "贪心",
        "difficulty": "困难",
        "frontend_id": "68",
        "title": "文本左右对齐",
        "time_complexity": "O(n · maxWidth)（n 为单词数，每词至多参与一行划分）",
        "space_complexity": "O(n)（结果行列表）",
        "description": """<p>给定单词数组 <code>words</code> 和行宽 <code>maxWidth</code>，重新排版使每行恰好 <code>maxWidth</code> 个字符，且除最后一行外左右两端对齐。</p>
<p>使用<strong>贪心</strong>：每行尽可能多放单词；行间用空格填充至行宽。若空格不能均分，<strong>左侧间隙</strong>比右侧多。最后一行<strong>左对齐</strong>，单词间仅一个空格，行尾用空格补齐至 <code>maxWidth</code>。</p>
<p>单词由非空格字符组成；每个单词长度在 <code>(0, maxWidth]</code>；<code>words</code> 非空。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：words = [\"This\", \"is\", \"an\", \"example\", \"of\", \"text\", \"justification.\"], maxWidth = 16</div>
    <div class="example-output">输出：[\"This    is    an\", \"example  of text\", \"justification.  \"]</div>
    <p>第一行两端对齐；最后一行左对齐且末尾补空格。</p>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：words = [\"What\",\"must\",\"be\",\"acknowledgment\",\"shall\",\"be\"], maxWidth = 16</div>
    <div class="example-output">输出：[\"What   must   be\", \"acknowledgment  \", \"shall be        \"]</div>
    <p>仅一个单词的行（如第二行）左对齐；最后一行单词间单空格，尾部补空格。</p>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：words = [\"Science\",\"is\",\"what\",\"we\",\"understand\",\"well\",\"enough\",\"to\",\"explain\",\"to\",\"a\",\"computer.\",\"Art\",\"is\",\"everything\",\"else\",\"we\",\"do\"], maxWidth = 20</div>
    <div class="example-output">输出：6 行，每行长度均为 20（见 LeetCode 题面）。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：当前待排版行的<strong>第一个单词</strong>在 <code>words</code> 中的下标，初始为 0<br><b>维护</b>：每输出一行后，<code>i</code> 跳到该行最后一个单词的下一位置<br><b>更新</b>：<code>i = j</code>，其中 <code>j</code> 为本行贪心选出的单词区间右端点（不含）</td></tr>
    <tr><td><code>j</code></td><td>int</td><td><b>定义</b>：本行单词区间的右边界（开区间），即本行单词为 <code>words[i..j-1]</code><br><b>维护</b>：从 <code>i+1</code> 起贪心扩展：若再加入 <code>words[j]</code> 后「字符 + 单词间至少 1 空格」仍 ≤ <code>maxWidth</code>，则 <code>j++</code><br><b>更新</b>：无法再放单词时停止，用 <code>[i, j)</code> 构造当前行</td></tr>
    <tr><td><code>num_words</code> / <code>gaps</code></td><td>int</td><td><b>定义</b>：<code>num_words = j - i</code>；两端对齐时单词间间隙数为 <code>gaps = num_words - 1</code><br><b>维护</b>：本行字符总长 <code>total_chars = sum(len(words[k]) for k in range(i,j))</code>，待分配空格 <code>total_spaces = maxWidth - total_chars</code><br><b>更新</b>：均分 <code>base = total_spaces // gaps</code>，前 <code>extra = total_spaces % gaps</code> 个间隙各多 1 个空格（左侧优先）</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：枚举所有「在哪断行」的组合，对每种方案检查能否填满每行并评分——组合数指数级，不可行。</p>
<p class="thinking-step">2. 题目要求<strong>贪心放词</strong>：每行在不超过 <code>maxWidth</code> 的前提下尽量多放单词（单词间至少 1 空格）。断行方式因此唯一确定，只需模拟排版。</p>
<p class="thinking-step">3. 重复在哪里？每一行的构造逻辑相同：先贪心定 <code>[i,j)</code>，再按「是否最后一行 / 是否单词数为 1」分支处理空格。</p>
<p class="thinking-step">4. <strong>最后一行</strong>或<strong>本行只有一个单词</strong>：左对齐，单词间单空格，行尾补空格至 <code>maxWidth</code>（不能两端对齐）。</p>
<p class="thinking-step">5. 否则两端对齐：总空格均分到 <code>gaps</code> 个间隙，余数 <code>extra</code> 从左到右前 <code>extra</code> 个间隙各 +1，保证左侧空格不少于右侧。</p>""",
        "code_steps": """<p class="code-step">1. <code>res = []</code>，<code>i = 0</code>；当 <code>i &lt; n</code> 时处理一行</p>
<p class="code-step">2. 贪心：令 <code>line_len = len(words[i])</code>，<code>j = i+1</code>；当 <code>j &lt; n</code> 且 <code>line_len + 1 + len(words[j]) &lt;= maxWidth</code> 时更新 <code>line_len</code> 并 <code>j++</code></p>
<p class="code-step">3. 若 <code>j == n</code>（最后一行）或 <code>j - i == 1</code>：行串 <code>\" \".join(words[i:j])</code>，末尾补 <code>\" \" * (maxWidth - len(line))</code></p>
<p class="code-step">4. 否则：计算 <code>total_spaces</code> 与 <code>gaps</code>，循环拼接单词与 <code>base + (1 if k &lt; extra else 0)</code> 个空格</p>
<p class="code-step">5. <code>res.append(line)</code>，<code>i = j</code>，直至单词用完</p>""",
        "code_python": """class Solution:
    def fullJustify(self, words: list[str], maxWidth: int) -> list[str]:
        res = []
        i, n = 0, len(words)
        while i < n:
            line_len = len(words[i])
            j = i + 1
            while j < n and line_len + 1 + len(words[j]) <= maxWidth:
                line_len += 1 + len(words[j])
                j += 1
            cnt = j - i
            if j == n or cnt == 1:
                line = " ".join(words[i:j])
                line += " " * (maxWidth - len(line))
            else:
                chars = sum(len(w) for w in words[i:j])
                spaces = maxWidth - chars
                gaps = cnt - 1
                base, extra = divmod(spaces, gaps)
                parts = []
                for k in range(cnt - 1):
                    parts.append(words[i + k])
                    parts.append(" " * (base + (1 if k < extra else 0)))
                parts.append(words[j - 1])
                line = "".join(parts)
            res.append(line)
            i = j
        return res""",
        "code_cpp": """class Solution {
public:
    vector<string> fullJustify(vector<string>& words, int maxWidth) {
        vector<string> res;
        int n = (int)words.size();
        for (int i = 0; i < n; ) {
            int lineLen = (int)words[i].size();
            int j = i + 1;
            while (j < n && lineLen + 1 + (int)words[j].size() <= maxWidth) {
                lineLen += 1 + (int)words[j].size();
                ++j;
            }
            int cnt = j - i;
            string line;
            if (j == n || cnt == 1) {
                for (int k = i; k < j; ++k) {
                    if (k > i) line += ' ';
                    line += words[k];
                }
                line += string(maxWidth - (int)line.size(), ' ');
            } else {
                int chars = 0;
                for (int k = i; k < j; ++k) chars += (int)words[k].size();
                int spaces = maxWidth - chars;
                int gaps = cnt - 1;
                int base = spaces / gaps, extra = spaces % gaps;
                for (int k = 0; k < cnt - 1; ++k) {
                    line += words[i + k];
                    int s = base + (k < extra ? 1 : 0);
                    line += string(s, ' ');
                }
                line += words[j - 1];
            }
            res.push_back(line);
            i = j;
        }
        return res;
    }
};
// 时间 O(n·maxWidth)，空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 最后一行仍做两端对齐：必须判断 <code>j == n</code>，最后一行只能左对齐 + 尾部补空格。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 单行只有一个单词时误用均分空格：该行同样左对齐，右侧用空格填满。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 贪心放词时忘记单词间至少 1 空格：扩展条件应是 <code>line_len + 1 + len(words[j]) &lt;= maxWidth</code>，不是直接加单词长度。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：仅一个词</div>
    <code>words=[\"a\"], maxWidth=5 → \"a    \"</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：最后一行多词</div>
    <code>\"shall be\"</code> 在行宽 16 下为 <code>\"shall be        \"</code>（词间单空格，尾部补满）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：空格余数偏左</div>
    <code>\"What must be\"</code>：3 词 2 间隙，多余空格给左侧间隙
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：整行一词占满</div>
    <code>\"acknowledgment\"</code> 在行宽 16 → 词后补 2 个空格
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：行宽等于单词长</div>
    每行只能放一个单词，全部左对齐补尾空格
</div>""",
    },

    "sqrtx": {
        "type": "二分查找",
        "difficulty": "简单",
        "frontend_id": "69",
        "title": "x 的平方根",
        "time_complexity": "O(log x)",
        "space_complexity": "O(1)",
        "description": """<p>给你一个非负整数 <code>x</code>，计算并返回 <code>x</code> 的<strong>算术平方根</strong>。</p>
<p>由于返回类型是整数，结果只保留<strong>整数部分</strong>，小数部分将被舍去。</p>
<p><strong>注意：</strong>不允许使用任何内置指数函数和算符，例如 <code>pow(x, 0.5)</code> 或者 <code>x ** 0.5</code>。</p>
<p><code>0 &lt;= x &lt;= 2<sup>31</sup> - 1</code></p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：x = 4</div>
    <div class="example-output">输出：2</div>
    <div class="example-explain"><code>2 × 2 = 4</code>，整数部分为 2。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：x = 8</div>
    <div class="example-output">输出：2</div>
    <div class="example-explain">8 的算术平方根约为 2.828…，舍去小数得 2。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>l, r</code></td><td>int</td><td><b>定义</b>：待考察的「候选整数根」的左右边界，初始 <code>l=0</code>、<code>r=x</code>（<code>x≥1</code> 时可缩为 <code>r=x//2</code>）<br><b>维护</b>：真实答案（最大整数 <code>ans</code> 满足 <code>ans² ≤ x</code>）始终在 <code>[l, r]</code> 内<br><b>更新</b>：根据 <code>mid²</code> 与 <code>x</code> 比较，每轮排除约一半候选</td></tr>
    <tr><td><code>mid</code></td><td>int</td><td><b>定义</b>：当前候选根 <code>(l + r) // 2</code><br><b>维护</b>：将整数区间切成左段 <code>[l, mid]</code> 与右段 <code>[mid+1, r]</code><br><b>更新</b>：若 <code>mid² ≤ x</code> 说明 <code>mid</code> 可行且可能还有更大根，记录 <code>ans=mid</code> 并令 <code>l=mid+1</code>；否则 <code>r=mid-1</code></td></tr>
    <tr><td><code>ans</code></td><td>int</td><td><b>定义</b>：目前为止找到的「最大整数根」，满足 <code>ans² ≤ x</code><br><b>维护</b>：随二分推进单调不降；循环结束时即为题目要求的整数平方根<br><b>更新</b>：每当 <code>mid² ≤ x</code> 时令 <code>ans = mid</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 我先想暴力：从 0 开始逐个试 <code>k</code>，直到 <code>(k+1)² &gt; x</code>，返回 <code>k</code>——最坏 O(√x)，在 <code>x</code> 接近 2³¹ 时太慢。</p>
<p class="thinking-step">2. 重复在哪里？候选答案是一串<strong>升序整数</strong> <code>0,1,2,…</code>，满足「<code>k² ≤ x</code>」的性质在 <code>k</code> 增大时从真变假——等价于找最大的 <code>k</code> 使 <code>k² ≤ x</code>，和有序数组上找边界一样适合二分。</p>
<p class="thinking-step">3. 关键转化：在 <code>[0, x]</code>（或 <code>[0, x//2]</code>）上二分 <code>mid</code>：若 <code>mid*mid ≤ x</code>，说明 <code>mid</code> 可行且答案至少为 <code>mid</code>，记录 <code>ans</code> 并向右搜；否则 <code>mid</code> 太大，向左缩。</p>
<p class="thinking-step">4. 例 <code>x=8</code>：<code>mid=4</code> 时 16&gt;8 缩左；<code>mid=2</code> 时 4≤8 记 <code>ans=2</code> 再试更大；<code>mid=3</code> 时 9&gt;8 结束，返回 2。</p>
<p class="thinking-step">5. 乘法用 <code>mid * mid</code> 时注意 Python 无限精度；C++ 可用 <code>(long long)mid * mid</code> 防溢出。整体 O(log x) 次判定，空间 O(1)。</p>""",
        "code_steps": """<p class="code-step">1. 特判 <code>x &lt; 2</code> 直接返回 <code>x</code>（0→0，1→1）</p>
<p class="code-step">2. 初始化 <code>l=2</code>、<code>r=x//2</code>、<code>ans=1</code></p>
<p class="code-step">3. 当 <code>l &lt;= r</code>：取 <code>mid = (l + r) // 2</code></p>
<p class="code-step">4. 若 <code>mid * mid &lt;= x</code>：令 <code>ans = mid</code>，<code>l = mid + 1</code>（尝试更大的根）</p>
<p class="code-step">5. 否则 <code>r = mid - 1</code>；循环结束返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def mySqrt(self, x: int) -> int:
        if x < 2:
            return x
        l, r = 2, x // 2
        ans = 1
        while l <= r:
            mid = (l + r) // 2
            if mid * mid <= x:
                ans = mid          # mid 可行，记录并往更大试
                l = mid + 1
            else:
                r = mid - 1          # mid 太大
        return ans""",
        "code_cpp": """class Solution {
public:
    int mySqrt(int x) {
        if (x < 2) return x;
        int l = 2, r = x / 2, ans = 1;
        while (l <= r) {
            long long mid = l + (r - l) / 2;
            if (mid * mid <= x) {
                ans = (int)mid;    // mid 可行，记录并往更大试
                l = (int)mid + 1;
            } else {
                r = (int)mid - 1;  // mid 太大
            }
        }
        return ans;
    }
};
// 时间 O(log x)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> C++ 中 <code>mid * mid</code> 用 <code>int</code> 相乘可能溢出，应转 <code>long long</code> 再比 <code>x</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 题目要的是<strong>整数部分</strong>（向下取整），不是四舍五入；<code>x=8</code> 应返回 2 而非 3。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 二分写法要维护「最大可行 <code>ans</code>」并在 <code>mid² ≤ x</code> 时 <code>l = mid + 1</code>；若误用「找第一个 <code>mid² &gt; x</code>」需记得返回 <code>mid - 1</code>，与本题语义一致但易写错边界。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：x = 0</div>
    <code>0 → 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：完全平方数</div>
    <code>x = 4 → 2</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：非完全平方</div>
    <code>x = 8 → 2</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：大整数</div>
    <code>x = 2147483647 → 46340</code>（验证不溢出、不调用内置 pow）
</div>""",
    },

    "climbing-stairs": {
        "type": "一维DP",
        "difficulty": "简单",
        "frontend_id": "70",
        "title": "爬楼梯",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>假设你正在爬楼梯。需要 <code>n</code> 阶你才能到达楼顶。</p>
<p>每次你可以爬 <code>1</code> 或 <code>2</code> 个台阶。你有多少种不同的方法可以爬到楼顶呢？</p>
<p><code>1 &lt;= n &lt;= 45</code></p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：n = 2</div>
    <div class="example-output">输出：2</div>
    <div class="example-explain">有两种方法：1 阶 + 1 阶；或一次爬 2 阶。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：n = 3</div>
    <div class="example-output">输出：3</div>
    <div class="example-explain">三种方法：1+1+1；1+2；2+1。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>dp[i]</code>（或 <code>prev, cur</code>）</td><td>int</td><td><b>定义</b>：到达第 <code>i</code> 阶台阶的方法总数（<code>i</code> 从 0 到 <code>n</code>，其中 <code>dp[0]=1</code> 表示站在地面）<br><b>维护</b>：最后一跳要么从 <code>i-1</code> 跨 1 阶上来，要么从 <code>i-2</code> 跨 2 阶上来，两种来源的方法数相加<br><b>更新</b>：<code>dp[i] = dp[i-1] + dp[i-2]</code>；滚动数组时 <code>cur = prev + cur</code> 再整体前移</td></tr>
    <tr><td><code>prev</code></td><td>int</td><td><b>定义</b>：上一阶（相当于 <code>dp[i-2]</code>）的方法数<br><b>维护</b>：每推进一步，原来的 <code>cur</code> 变成新的 <code>prev</code><br><b>更新</b>：初始 <code>prev=1</code>（对应 <code>dp[0]</code> 或 <code>dp[1]</code> 的上一状态，依实现从 <code>n=1</code> 或 <code>n=2</code> 起循环）</td></tr>
    <tr><td><code>cur</code></td><td>int</td><td><b>定义</b>：当前阶（相当于 <code>dp[i-1]</code> 或正在计算的 <code>dp[i]</code>）的方法数<br><b>维护</b>：每轮用 <code>prev + cur</code> 得到下一阶，再滚动赋值<br><b>更新</b>：初始 <code>cur=1</code>（<code>n=1</code> 只有一种爬法）；循环 <code>n-2</code> 或 <code>n-1</code> 次后 <code>cur</code> 即为答案</td></tr>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：从低阶向第 <code>n</code> 阶推进的循环计数<br><b>维护</b>：<code>for _ in range(2, n+1)</code> 或等价次数，每轮只依赖前两阶状态<br><b>更新</b>：每轮计算新 <code>cur</code> 并滚动 <code>prev</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 最直接：对每一步枚举「下一步走 1 阶还是 2 阶」，用 DFS 回溯数所有路径，指数级分支，<code>n=45</code> 必超时。</p>
<p class="thinking-step">2. 重复在哪里？到达第 <code>i</code> 阶的路径数，只取决于「到达 <code>i-1</code> 再迈 1 步」和「到达 <code>i-2</code> 再迈 2 步」——子问题 <code>f(i)</code> 与具体路径无关，只与阶数有关，大量子树重复计算。</p>
<p class="thinking-step">3. 关键转化：定义 <code>f(i)</code> = 到第 <code>i</code> 阶的方法数，则 <code>f(i) = f(i-1) + f(i-2)</code>，边界 <code>f(1)=1, f(2)=2</code>（或 <code>f(0)=1, f(1)=1</code> 再推）。这就是斐波那契数列，与 #509 同源。</p>
<p class="thinking-step">4. 手推 <code>n=3</code>：<code>f(1)=1, f(2)=2, f(3)=f(2)+f(1)=3</code>，对应 1+1+1、1+2、2+1，与样例一致。</p>
<p class="thinking-step">5. 数组版 O(n) 空间可压成两个变量 <code>prev, cur</code> 滚动，每阶 O(1) 更新，总时间 O(n)、空间 O(1)。</p>""",
        "code_steps": """<p class="code-step">1. 特判 <code>n &lt;= 2</code>：直接返回 <code>n</code>（1→1 种，2→2 种）</p>
<p class="code-step">2. 初始化 <code>prev = 1</code>、<code>cur = 2</code>（分别表示到第 1、2 阶的方法数）</p>
<p class="code-step">3. 循环 <code>i</code> 从 3 到 <code>n</code>：令 <code>nxt = prev + cur</code></p>
<p class="code-step">4. 滚动：<code>prev = cur</code>，<code>cur = nxt</code></p>
<p class="code-step">5. 循环结束返回 <code>cur</code>（即到第 <code>n</code> 阶的方法数）</p>""",
        "code_python": """class Solution:
    def climbStairs(self, n: int) -> int:
        if n <= 2:
            return n
        prev, cur = 1, 2
        for _ in range(3, n + 1):
            nxt = prev + cur
            prev, cur = cur, nxt
        return cur""",
        "code_cpp": """class Solution {
public:
    int climbStairs(int n) {
        if (n <= 2) return n;
        int prev = 1, cur = 2;
        for (int i = 3; i <= n; ++i) {
            int nxt = prev + cur;
            prev = cur;
            cur = nxt;
        }
        return cur;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 边界下标：若用 <code>dp[0]=1, dp[1]=1</code> 推斐波那契，注意循环起点与最终返回的是 <code>dp[n]</code> 还是 <code>dp[n-1]</code>，不要与「<code>n=2</code> 返回 2」的题意搞混。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 递归不加记忆化会重复计算同一阶，<code>n=45</code> 会栈/时间爆炸；要么 memo，要么改迭代滚动。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 滚动更新顺序：须先算 <code>nxt = prev + cur</code> 再赋值，不能在同一行错误覆盖导致少加一项。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：n = 1</div>
    <code>1 → 1</code>（只能一步一阶）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：n = 2</div>
    <code>2 → 2</code>（1+1 或 2）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：n = 3</div>
    <code>3 → 3</code>（官方示例 2）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：较大 n</div>
    <code>n = 45</code>（题目上限，验证 O(n) 迭代在 int 范围内：结果 1836311903）
</div>""",
    },

    "clone-graph": {
        "type": "图BFS",
        "difficulty": "中等",
        "frontend_id": "133",
        "title": "克隆图",
        "time_complexity": "O(V + E)",
        "space_complexity": "O(V)",
        "description": """<p>给你无向<strong>连通</strong>图中一个节点的引用，请你返回该图的<strong>深拷贝</strong>（克隆）。</p>
<p>图中的每个节点都包含它的值 <code>val</code>（<code>int</code>）和其邻居的列表（<code>list[Node]</code>）。</p>
<pre class="lc-code">
class Node {
    public int val;
    public List&lt;Node&gt; neighbors;
}</pre>
<p>简单起见，每个节点的值都和它的索引相同。给定节点将始终是图中的第一个节点（值为 1）。你必须将<strong>给定节点的拷贝</strong>作为对克隆图的引用返回。</p>
<p>图中节点数 <code>[0, 100]</code>；节点值唯一；无重复边、无自环；图为连通图。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：adjList = [[2,4],[1,3],[2,4],[1,3]]</div>
    <div class="example-output">输出：[[2,4],[1,3],[2,4],[1,3]]</div>
    <div class="example-explain">4 个节点：1 邻接 2、4；2 邻接 1、3；3 邻接 2、4；4 邻接 1、3。克隆后结构相同，但各 <code>Node</code> 对象均为新分配。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：adjList = [[]]</div>
    <div class="example-output">输出：[[]]</div>
    <div class="example-explain">只有一个值为 1 的节点，无任何邻居。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：adjList = []</div>
    <div class="example-output">输出：[]</div>
    <div class="example-explain">图为空，不含任何节点，应返回 <code>null</code>。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>mp</code></td><td>dict / map&lt;Node*,Node*&gt;</td><td><b>定义</b>：原图节点 → 已创建克隆节点的映射，保证同一原节点只克隆一次、邻居可复用同一克隆体<br><b>维护</b>：首次从 BFS 到达某原节点时立刻为其 <code>new Node(val)</code> 并登记；后续仅通过 <code>mp</code> 取克隆指针挂边<br><b>更新</b>：起点入队前先 <code>mp[node]=Node(node.val)</code>；发现邻居 <code>v</code> 未在表中则新建并入队</td></tr>
    <tr><td><code>q</code></td><td>deque</td><td><b>定义</b>：待处理「原图节点」的 BFS 队列，保证按连通块顺序扩展克隆体的邻居表<br><b>维护</b>：队头出队后对每个原邻居补全 <code>mp[cur].neighbors</code> 并可能让新原节点入队<br><b>更新</b>：初始入队给定 <code>node</code>；仅当 <code>v ∉ mp</code> 时把 <code>v</code> 入队</td></tr>
    <tr><td><code>cur</code></td><td>Node*（原）</td><td><b>定义</b>：本轮正在为其克隆体 <code>mp[cur]</code> 连接全部无向边的原图节点<br><b>维护</b>：遍历 <code>cur.neighbors</code>，将 <code>mp[nb]</code> 追加进克隆邻接表（无向图每条边处理一次即可方向一致）<br><b>更新</b>：每次 <code>q.popleft()</code> 得到</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：深拷贝整个邻接表结构——但对每个节点「new 一个副本」时，邻居指针仍指向<strong>原图</strong> 或错误重复 new，同一拓扑在不同边上会对应多个互不关联的克隆，判题会失败。</p>
<p class="thinking-step">2. 重复在哪里？无向连通图中，节点值唯一，「原节点 identity」与「克隆节点」必须一对一；每条边 (u,v) 在克隆图上要连的是 (clone(u), clone(v))，而 clone(u) 依赖 u 是否已建过。</p>
<p class="thinking-step">3. 核心：哈希表 <code>原 → 克隆</code>。走到原节点 u 时，若表中没有就先创建 clone(u)；接着把每个邻居 v 的 clone(v) 挂到 clone(u).neighbors——若 v 尚未克隆则递归/BFS 继续。</p>
<p class="thinking-step">4. 用 BFS：从给定节点入队，出队时补全邻居边并扩展新顶点，与 #127 单词接龙同属「图上层次扩展」，但边来自显式邻接表、且需维护克隆映射。</p>
<p class="thinking-step">5. <code>node is null</code>（空图）直接返回 null；单点无邻居时映射里只有起点、邻居列表为空。整张图每个点与每条边各访问常数次，O(V+E)。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>node is None</code>，返回 <code>None</code></p>
<p class="code-step">2. 创建空映射 <code>mp</code>，<code>mp[node] = Node(node.val)</code>，队列入 <code>node</code></p>
<p class="code-step">3. BFS：出队 <code>cur</code>，遍历 <code>cur.neighbors</code> 中每个 <code>nb</code></p>
<p class="code-step">4. 若 <code>nb ∉ mp</code>，则 <code>mp[nb]=Node(nb.val)</code> 并将 <code>nb</code> 入队</p>
<p class="code-step">5. 将 <code>mp[nb]</code> 追加到 <code>mp[cur].neighbors</code></p>
<p class="code-step">6. 返回 <code>mp[node]</code>（给定节点的克隆根）</p>""",
        "code_python": """from collections import deque
from typing import Optional

# class Node:
#     def __init__(self, val=0, neighbors=None):
#         self.val = val
#         self.neighbors = neighbors if neighbors is not None else []

class Solution:
    def cloneGraph(self, node: Optional['Node']) -> Optional['Node']:
        if node is None:
            return None
        mp = {node: Node(node.val)}
        q = deque([node])
        while q:
            cur = q.popleft()
            clone = mp[cur]
            for nb in cur.neighbors:
                if nb not in mp:
                    mp[nb] = Node(nb.val)
                    q.append(nb)
                clone.neighbors.append(mp[nb])
        return mp[node]""",
        "code_cpp": """/*
// Definition for a Node.
class Node {
public:
    int val;
    vector<Node*> neighbors;
    Node() { val = 0; neighbors = {}; }
    Node(int _val) { val = _val; neighbors = {}; }
};
*/

class Solution {
public:
    Node* cloneGraph(Node* node) {
        if (!node) return nullptr;
        unordered_map<Node*, Node*> mp;
        queue<Node*> q;
        mp[node] = new Node(node->val);
        q.push(node);
        while (!q.empty()) {
            Node* cur = q.front();
            q.pop();
            for (Node* nb : cur->neighbors) {
                if (!mp.count(nb)) {
                    mp[nb] = new Node(nb->val);
                    q.push(nb);
                }
                mp[cur]->neighbors.push_back(mp[nb]);
            }
        }
        return mp[node];
    }
};
// 时间 O(V+E)，空间 O(V)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 不做映射、对每个邻居直接 <code>new Node(nb.val)</code> 再递归：同一 <code>nb</code> 被多条边引用时会生成多个克隆，图结构错误且可能无限递归。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记 <code>adjList = []</code> 时入参为 <code>null</code>，须先判空再访问 <code>node.val</code> / 入队。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> DFS 写法若在「挂邻居」之后才登记映射，从 u 到 v 再到 u 可能重复创建；应<strong>在进入/发现节点时立刻</strong>写入 <code>mp</code>。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空图</div>
    <code>node = null → null</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：孤立单点</div>
    <code>adjList = [[]] → 一个克隆节点、neighbors 为空</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：两节点互连</div>
    <code>[[2],[1]]：clone(1) 与 clone(2) 互相指向，而非指向原图 1、2</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：较大连通图</div>
    <code>节点 ≤ 100、值唯一，验证映射大小等于 V、边数 2E 次 append</code>
</div>""",
    },

    "gas-station": {
        "type": "贪心",
        "difficulty": "中等",
        "frontend_id": "134",
        "title": "加油站",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>在一条环路上有 <code>n</code> 个加油站，其中第 <code>i</code> 个加油站有汽油 <code>gas[i]</code> 升。</p>
<p>你有一辆油箱容量无限的汽车，从第 <code>i</code> 个加油站开往第 <code>i+1</code> 个加油站需要消耗汽油 <code>cost[i]</code> 升。你从其中的一个加油站出发，开始时油箱为空。</p>
<p>给定两个整数数组 <code>gas</code> 和 <code>cost</code>，如果你可以按顺序绕环路行驶一周，则返回出发时加油站的编号，否则返回 <code>-1</code>。如果存在解，则<strong>保证</strong>它是<strong>唯一</strong>的。</p>
<p><code>n == gas.length == cost.length</code>，<code>1 &lt;= n &lt;= 10<sup>5</sup></code>，<code>0 &lt;= gas[i], cost[i] &lt;= 10<sup>4</sup></code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：gas = [1,2,3,4,5], cost = [3,4,5,1,2]</div>
    <div class="example-output">输出：3</div>
    <div class="example-explain">从 3 号站出发：到 4 站剩 8 升，经 0→1→2 再回到 3，全程油量始终非负，故起点为索引 3。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：gas = [2,3,4], cost = [3,4,3]</div>
    <div class="example-output">输出：-1</div>
    <div class="example-explain">任一起点都无法完成整圈：总补给不足以支付全程耗油。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>total</code></td><td>int</td><td><b>定义</b>：全程 <code>Σ(gas[i]-cost[i])</code>，表示绕圈一圈后油箱相对出发时的净增量<br><b>维护</b>：从左到右扫完所有站各累加一次差值，与起点无关<br><b>更新</b>：每步 <code>total += gas[i] - cost[i]</code>；若最终 <code>total &lt; 0</code> 则无解，直接返回 -1</td></tr>
    <tr><td><code>tank</code></td><td>int</td><td><b>定义</b>：从候选起点 <code>start</code> 出发，沿环路开到当前站 <code>i</code> 后车上的剩余汽油（尚未在 <code>i</code> 加油）<br><b>维护</b>：仅当 <code>tank ≥ 0</code> 时说明「从 <code>start</code> 能顺利开到 <code>i</code>」；一旦变负则 <code>start..i</code> 内任一站作起点都不合法<br><b>更新</b>：每站 <code>tank += gas[i] - cost[i]</code>；若 <code>tank &lt; 0</code> 则 <code>start = i+1</code> 且 <code>tank = 0</code></td></tr>
    <tr><td><code>start</code></td><td>int</td><td><b>定义</b>：当前唯一可能的合法出发站下标（题目保证若有解则唯一）<br><b>维护</b>：初值为 0；每当 <code>tank</code> 跌破 0，说明上一段候选区间不可能，起点右移到下一站<br><b>更新</b>：<code>tank &lt; 0</code> 时设 <code>start = i + 1</code>；扫描结束后若 <code>total ≥ 0</code> 则返回 <code>start</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：枚举起点 <code>s = 0..n-1</code>，模拟开车绕圈 <code>n</code> 步，每步加油再扣路段油耗；任一步油量为负则换起点，单次 O(n)，总 O(n²)。</p>
<p class="thinking-step">2. 重复在哪里？固定起点时要一步步累加「净收益」<code>gas[i]-cost[i]</code>；换起点时又从 0 重算，大量前缀和被重复计算。</p>
<p class="thinking-step">3. 全局必要条件：一圈总净油量 <code>Σ(gas-cost) ≥ 0</code>，否则无论如何都回不了起点；这是充分必要条件里的一半，可 O(n) 先判无解。</p>
<p class="thinking-step">4. 贪心缩小起点：从左扫维护 <code>tank</code> 和候选 <code>start</code>。若开到 <code>i</code> 时 <code>tank &lt; 0</code>，说明从 <code>start..i</code> 任一站出发都会在到达某站前断油（前面油量更少），故唯一可能起点只能 ≥ <code>i+1</code>，重置 <code>tank</code> 从新区间继续。</p>
<p class="thinking-step">5. 扫完一圈且 <code>total ≥ 0</code> 时，最后留下的 <code>start</code> 即为答案；与「总净增非负 + 最后一小段前缀可行」合在一起，保证整圈可行。单次扫描 O(n)、O(1) 空间。</p>""",
        "code_steps": """<p class="code-step">1. <code>total = tank = 0</code>，<code>start = 0</code></p>
<p class="code-step">2. 对 <code>i in 0..n-1</code>：<code>d = gas[i] - cost[i]</code>，<code>total += d</code>，<code>tank += d</code></p>
<p class="code-step">3. 若 <code>tank &lt; 0</code>：<code>start = i + 1</code>，<code>tank = 0</code>（抛弃不可行前缀）</p>
<p class="code-step">4. 若 <code>total &lt; 0</code> 返回 <code>-1</code>，否则返回 <code>start</code></p>""",
        "code_python": """class Solution:
    def canCompleteCircuit(self, gas: list[int], cost: list[int]) -> int:
        total = tank = 0
        start = 0
        n = len(gas)
        for i in range(n):
            d = gas[i] - cost[i]
            total += d
            tank += d
            if tank < 0:
                start = i + 1
                tank = 0
        return start if total >= 0 else -1""",
        "code_cpp": """class Solution {
public:
    int canCompleteCircuit(vector<int>& gas, vector<int>& cost) {
        long long total = 0, tank = 0;
        int start = 0;
        int n = gas.size();
        for (int i = 0; i < n; ++i) {
            int d = gas[i] - cost[i];
            total += d;
            tank += d;
            if (tank < 0) {
                start = i + 1;
                tank = 0;
            }
        }
        return total >= 0 ? start : -1;
    }
};
// 时间 O(n)，空间 O(1)；total 可用 long long 防溢出""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 只判断 <code>tank</code> 中途非负就返回 <code>start</code>，却忘记先算全程 <code>total</code>：总补给为负时必为 -1，不能信最后一次 <code>start</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> <code>tank &lt; 0</code> 时只改 <code>start</code> 却不把 <code>tank</code> 清零：会把「上一段失败路径」的负油量带到新起点，误判后续站。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 模拟时顺序搞错：应先到达站 <code>i</code> 并消耗 <code>cost[i-1]</code> 再在站 <code>i</code> 加 <code>gas[i]</code>；用差分 <code>gas[i]-cost[i]</code> 等价于「到站加油再走下一段」的环状扫描写法，不要对同一站重复加减。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：无解总量</div>
    <code>gas=[2,3,4], cost=[3,4,3] → -1</code>（<code>total &lt; 0</code>）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单站自环</div>
    <code>gas=[5], cost=[4] → 0</code>（加 5 耗 4 仍能回到 0 号站）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：起点不在 0</div>
    <code>gas=[1,2,3,4,5], cost=[3,4,5,1,2] → 3</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：首尾刚好平衡</div>
    <code>每站 gas[i]==cost[i]，n&gt;1 → 0</code>（总净增为 0，从 0 出发可一圈）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：大 n 防溢出</div>
    <code>Σ 可达 10^5×10^4；C++ 中 <code>total</code> 建议 long long</code>
</div>""",
    },

    "candy": {
        "type": "贪心",
        "difficulty": "困难",
        "frontend_id": "135",
        "title": "分发糖果",
        "time_complexity": "O(n)",
        "space_complexity": "O(n)",
        "description": """<p><code>n</code> 个孩子站成一排。给你一个整数数组 <code>ratings</code> 表示每个孩子的评分。</p>
<p>你需要按照以下要求给这些孩子分发糖果：</p>
<ul>
<li>每个孩子<strong>至少</strong>分配到 <code>1</code> 个糖果。</li>
<li>相邻两个孩子中，评分<strong>更高</strong>的那个会获得更多的糖果。</li>
</ul>
<p>请你给每个孩子分发糖果，计算并返回需要准备的<strong>最少</strong>糖果数目。</p>
<p><code>1 &lt;= n == ratings.length &lt;= 5 × 10<sup>4</sup></code>，<code>0 &lt;= ratings[i] &lt;= 5 × 10<sup>4</sup></code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：ratings = [1,0,2]</div>
    <div class="example-output">输出：5</div>
    <div class="example-explain">可分别分发 2、1、2 颗糖果：中间评分最低只得 1 颗，左右高峰各比邻居多 1 颗。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：ratings = [1,2,2]</div>
    <div class="example-output">输出：4</div>
    <div class="example-explain">第二个孩子比第一个高需 2 颗；第三个与第二个评分相同不要求更多，只需 1 颗。共 1+2+1=4。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>candies</code></td><td>int[n]</td><td><b>定义</b>：每个孩子最终分到的糖果数，初值全为 1（满足「至少一颗」）<br><b>维护</b>：同时满足「左邻居评分低则我多」与「右邻居评分低则我多」两条相邻约束<br><b>更新</b>：从左扫调高右侧高峰；从右扫用 <code>max</code> 调高左侧高峰，避免覆盖已满足的约束</td></tr>
    <tr><td><code>i</code>（左扫）</td><td>int</td><td><b>定义</b>：自左向右遍历时当前孩子下标<br><b>维护</b>：只处理 <code>ratings[i] &gt; ratings[i-1]</code> 的「上坡」关系<br><b>更新</b>：若上坡则 <code>candies[i] = candies[i-1] + 1</code>，否则保持 1（下坡或平台不在此步强加约束）</td></tr>
    <tr><td><code>i</code>（右扫）</td><td>int</td><td><b>定义</b>：自右向左遍历时当前孩子下标<br><b>维护</b>：只处理 <code>ratings[i] &gt; ratings[i+1]</code> 的「下坡对左侧更高」关系<br><b>更新</b>：<code>candies[i] = max(candies[i], candies[i+1] + 1)</code>，取 max 是因为左扫可能已给更大值</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：每个孩子糖果数从 1 试到 n，检查全局是否满足相邻规则，可行则记入答案；指数级或高多项式，完全不现实。</p>
<p class="thinking-step">2. 重复在哪里？「右边比我低我要多」和「左边比我低我要多」是同一类局部比较，却从两个方向互相牵扯：只从左贪心一次无法保证右侧下坡链，只从右一次又无法满足左侧上坡链。</p>
<p class="thinking-step">3. 拆开约束：从左到右只 enforce「若评分涨，则比左邻多 1 颗」——任意下坡或相等处暂时仍为 1，先得到满足所有<strong>左向</strong>约束的最省分配。</p>
<p class="thinking-step">4. 再从右到左：若比右邻高，则至少比右邻多 1；用 <code>max</code> 与左扫结果合并，因为左扫可能已在长上坡里给过更大糖果，不能右扫时减小。</p>
<p class="thinking-step">5. 手推 <code>[1,0,2]</code>：左扫在 <code>i=2</code> 因 <code>2&gt;0</code> 得 <code>candies=[1,1,2]</code>；右扫 <code>i=0</code> 因 <code>1&gt;0</code> 令 <code>c[0]=max(1,2)=2</code>，最终 <code>[2,1,2]</code> 合计 5。两次线性扫描 O(n)、O(n) 空间存数组。</p>""",
        "code_steps": """<p class="code-step">1. <code>n = len(ratings)</code>，<code>candies = [1] * n</code></p>
<p class="code-step">2. 左扫 <code>i=1..n-1</code>：若 <code>ratings[i] &gt; ratings[i-1]</code>，则 <code>candies[i] = candies[i-1] + 1</code></p>
<p class="code-step">3. 右扫 <code>i=n-2..0</code>：若 <code>ratings[i] &gt; ratings[i+1]</code>，则 <code>candies[i] = max(candies[i], candies[i+1] + 1)</code></p>
<p class="code-step">4. 返回 <code>sum(candies)</code></p>""",
        "code_python": """class Solution:
    def candy(self, ratings: list[int]) -> int:
        n = len(ratings)
        candies = [1] * n
        for i in range(1, n):
            if ratings[i] > ratings[i - 1]:
                candies[i] = candies[i - 1] + 1
        for i in range(n - 2, -1, -1):
            if ratings[i] > ratings[i + 1]:
                candies[i] = max(candies[i], candies[i + 1] + 1)
        return sum(candies)""",
        "code_cpp": """class Solution {
public:
    int candy(vector<int>& ratings) {
        int n = ratings.size();
        vector<int> candies(n, 1);
        for (int i = 1; i < n; ++i) {
            if (ratings[i] > ratings[i - 1])
                candies[i] = candies[i - 1] + 1;
        }
        for (int i = n - 2; i >= 0; --i) {
            if (ratings[i] > ratings[i + 1])
                candies[i] = max(candies[i], candies[i + 1] + 1);
        }
        long long total = 0;
        for (int c : candies) total += c;
        return (int)total;
    }
};
// 时间 O(n)，空间 O(n)；求和可用 long long""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 右扫时直接赋值 <code>candies[i] = candies[i+1] + 1</code> 而不用 <code>max</code>：会覆盖左扫在长上坡里已满足的更大糖果数，破坏左侧约束。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 评分<strong>相等</strong>时不能多给：只有严格 <code>&gt;</code> 才加糖果；<code>[1,2,2]</code> 中第三人不能因「相邻」被迫拿 2 颗。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 尝试一次遍历用单个变量维护：相邻约束是双向的，经典正确解需要两次方向扫描（或等价的增减数组技巧），一次扫无法同时最优。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单孩子</div>
    <code>ratings=[7] → 1</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：全线相等</div>
    <code>ratings=[2,2,2] → 3</code>（每人 1 颗）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：单调上升</div>
    <code>ratings=[1,2,3,4] → 1+2+3+4=10</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：谷形 [1,0,2]</div>
    <code>→ 5</code>（两侧峰需右扫补左侧比谷高）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：长下坡链</div>
    <code>ratings=[5,4,3,2,1] → 5</code>（左扫全 1，右扫从右端递增加 candies[0]）
</div>""",
    },

    "single-number": {
        "type": "位运算",
        "difficulty": "简单",
        "frontend_id": "136",
        "title": "只出现一次的数字",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>给你一个 <strong>非空</strong> 整数数组 <code>nums</code> ，除了某个元素只出现一次以外，其余每个元素均出现两次。找出那个只出现了一次的元素。</p>
<p>你必须设计并实现线性时间复杂度的算法来解决此问题，且该算法只使用常量额外空间。</p>
<p><code>1 &lt;= nums.length &lt;= 3 × 10<sup>4</sup></code>，<code>-3 × 10<sup>4</sup> &lt;= nums[i] &lt;= 3 × 10<sup>4</sup></code>，除某个元素仅出现一次外，其余均出现两次。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [2,2,1]</div>
    <div class="example-output">输出：1</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [4,1,2,1,2]</div>
    <div class="example-output">输出：4</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：nums = [1]</div>
    <div class="example-output">输出：1</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>xor</code></td><td>int</td><td><b>定义</b>：当前已扫描元素按位异或的累积结果，初值 0（异或幺元）<br><b>维护</b>：同一数字出现偶数次异或后为 0，最终仅剩「只出现一次」的数字<br><b>更新</b>：每扫到一个 <code>nums[i]</code>，令 <code>xor ^= nums[i]</code></td></tr>
    <tr><td><code>nums[i]</code></td><td>int</td><td><b>定义</b>：当前待合并进累积异或的数组元素<br><b>维护</b>：从左到右单次遍历，每个元素恰好参与一次异或<br><b>更新</b>：循环变量 <code>i</code> 自增，直至 <code>i == n</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：用哈希表统计每个数出现次数，再找计数为 1 的数——O(n) 时间、O(n) 额外空间，满足时间但不满足「常量空间」。</p>
<p class="thinking-step">2. 重复在哪里？成对出现的数字在「谁和谁相同」上重复，但我们只关心<strong>出现奇数次</strong>的那个数；配对信息可以用代数消掉，不必真的记频次表。</p>
<p class="thinking-step">3. 异或性质：<code>a ^ a = 0</code>、<code>a ^ 0 = a</code>、交换结合律——把全部元素异或起来，成对相同的会相互抵消为 0，剩下就是单元素。</p>
<p class="thinking-step">4. 手推 <code>[4,1,2,1,2]</code>：顺序异或可任意重排，等价于 <code>4 ^ (1^1) ^ (2^2) = 4</code>，与顺序无关。</p>
<p class="thinking-step">5. 一遍扫完、只留一个整型变量，O(n) 时间、O(1) 空间，正好贴合题面要求。</p>""",
        "code_steps": """<p class="code-step">1. <code>xor = 0</code></p>
<p class="code-step">2. 遍历 <code>nums</code>，对每个 <code>x</code> 执行 <code>xor ^= x</code></p>
<p class="code-step">3. 返回 <code>xor</code></p>""",
        "code_python": """class Solution:
    def singleNumber(self, nums: list[int]) -> int:
        xor = 0
        for x in nums:
            xor ^= x
        return xor""",
        "code_cpp": """class Solution {
public:
    int singleNumber(vector<int>& nums) {
        int xor = 0;
        for (int x : nums)
            xor ^= x;
        return xor;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 本题假设「其余均出现<strong>两次</strong>」——若出现三次（见 LeetCode 137）则一次异或不够，需用出现次数对 3 取模的位计数法，别与 136 混用同一套模板。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 用「异或和」当校验却忘记<strong>初始 xor=0</strong>：单独一个元素时输出应为该元素本身，初值错会导致整体偏移。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 排序后相邻去重或双指针需要 O(n log n) 且思路复杂——能 O(n) XOR 时不要过度设计。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单元素</div>
    <code>nums = [1] → 1</code>（直接返回唯一值）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单元素在末尾</div>
    <code>nums = [2,2,1] → 1</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：单元素在开头</div>
    <code>nums = [4,1,2,1,2] → 4</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：含负数</div>
    <code>nums = [-1,-1,5] → 5</code>（异或对补码同样成立）
</div>""",
    },

    "single-number-ii": {
        "type": "位运算",
        "difficulty": "中等",
        "frontend_id": "137",
        "title": "只出现一次的数字 II",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>给你一个整数数组 <code>nums</code>，除某个元素仅出现 <strong>一次</strong> 外，其余每个元素都恰出现 <strong>三次</strong>。请你找出并返回那个只出现了一次的元素。</p>
<p>你必须设计并实现<strong>线性时间</strong>复杂度、<strong>常数级空间</strong>的算法。</p>
<p><code>1 &lt;= nums.length &lt;= 3 × 10<sup>4</sup></code>，<code>-2<sup>31</sup> &lt;= nums[i] &lt;= 2<sup>31</sup> - 1</code>，除某元素恰好出现 1 次外，其余均恰好出现 3 次。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [2,2,3,2]</div>
    <div class="example-output">输出：3</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [0,1,0,1,0,1,99]</div>
    <div class="example-output">输出：99</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>ones</code></td><td>int（位掩码）</td><td><b>定义</b>：按位记录「该二进制位在已扫描元素中出现次数 mod 3 的余数为 1」的位集合，初值 0<br><b>维护</b>：出现 3 次的数每位都会经历 0→1→2→0，最终只有「出现 1 次」的数会在 <code>ones</code> 上留下该位的 1<br><b>更新</b>：见每轮 <code>num</code> 后 <code>ones = (ones ^ num) &amp; ~twos</code></td></tr>
    <tr><td><code>twos</code></td><td>int（位掩码）</td><td><b>定义</b>：按位记录「该位出现次数 mod 3 的余数为 2」的位集合，初值 0<br><b>维护</b>：与 <code>ones</code> 共同参与三态有限自动机，禁止同一位同时在两者中为 1（用 <code>&amp; ~</code> 互斥）<br><b>更新</b>：见每轮 <code>num</code> 后 <code>twos = (twos ^ num) &amp; ~ones</code>（须在更新 <code>ones</code> 之后）</td></tr>
    <tr><td><code>num</code></td><td>int</td><td><b>定义</b>：当前扫入的数组元素<br><b>维护</b>：从左到右单次遍历，每个元素驱动一次状态转移<br><b>更新</b>：循环取下一位，直至数组结束</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：哈希表统计频次，找计数为 1 的键——O(n) 时间但 O(n) 空间，不满足「常数空间」。</p>
<p class="thinking-step">2. 重复在哪里？成组出现三次的数字会在「第几次见到这一位」上重复；我们不需要记住是哪个数，只需知道<strong>每一位上 1 被累计了几次 mod 3</strong>。</p>
<p class="thinking-step">3. 逐位思路：对 32 个二进制位分别统计全数组中该位为 1 的次数，再 <code>% 3</code> 拼回整数——O(32n)=O(n) 时间、O(1) 空间，但写 32 层循环臃肿。</p>
<p class="thinking-step">4. 压缩：每一位独立地只有三种余数状态 {0,1,2}，用两个位掩码 <code>ones</code>（余 1）与 <code>twos</code>（余 2）并行编码全部 32 位；见到 <code>num</code> 时对所有位同时做三态转移，等价于「对该位计数 +num 的此位，再 mod 3」。</p>
<p class="thinking-step">5. 与 #136 对比：两次 XOR 可消「出现 2 次」；出现 3 次要用 mod 3 计数，不能一股脑异或。</p>
<p class="thinking-step">6. 扫完返回 <code>ones</code>：恰出现三次的数各 bit 会归零；只出现一次的那一项的余数 1 状态留在 <code>ones</code> 里，即答案。</p>""",
        "code_steps": """<p class="code-step">1. <code>ones = 0</code>，<code>twos = 0</code></p>
<p class="code-step">2. 遍历每个 <code>num</code>：</p>
<p class="code-step">3. &nbsp;&nbsp;&nbsp;<code>ones = (ones ^ num) &amp; ~twos</code></p>
<p class="code-step">4. &nbsp;&nbsp;&nbsp;<code>twos = (twos ^ num) &amp; ~ones</code>（顺序固定：先算 ones 再算 twos）</p>
<p class="code-step">5. 返回 <code>ones</code></p>""",
        "code_python": """class Solution:
    def singleNumber(self, nums: list[int]) -> int:
        ones = 0  # 各位 mod3 余 1 的位掩码
        twos = 0  # 各位 mod3 余 2 的位掩码
        for num in nums:
            ones = (ones ^ num) & ~twos
            twos = (twos ^ num) & ~ones
        return ones""",
        "code_cpp": """class Solution {
public:
    int singleNumber(vector<int>& nums) {
        int ones = 0, twos = 0;
        for (int num : nums) {
            ones = (ones ^ num) & ~twos;
            twos = (twos ^ num) & ~ones;
        }
        return ones;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 与 #136 混淆：本题是「其余出现<strong>三次</strong>」，全体 XOR 无法抵消，必须用 mod 3 位计数或 <code>ones/twos</code> 状态机。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 两行更新的<strong>顺序不能反</strong>：须先 <code>ones = (ones ^ num) &amp; ~twos</code>，再 <code>twos = (twos ^ num) &amp; ~ones</code>，否则互斥约束被破坏。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记 <code>&amp; ~twos</code> / <code>&amp; ~ones</code>：缺了掩码会让同一位在 <code>ones</code> 与 <code>twos</code> 同时为 1，状态非法。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 返回值写成 <code>ones ^ twos</code> 或只盯 <code>twos</code>：本题最终答案就是扫完后的 <code>ones</code>。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单次元素</div>
    <code>nums = [7] → 7</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单元素夹在三个重复中</div>
    <code>nums = [2,2,3,2] → 3</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：多组三元组 + 一个单元素</div>
    <code>nums = [0,1,0,1,0,1,99] → 99</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：负数</div>
    <code>nums = [-5,-5,-5,8] → 8</code>（补码下按位状态机同样成立）
</div>""",
    },

    "copy-list-with-random-pointer": {
        "type": "哈希表",
        "difficulty": "中等",
        "frontend_id": "138",
        "title": "随机链表的复制",
        "time_complexity": "O(n)",
        "space_complexity": "O(n)",
        "description": """<p>给你一个长度为 <code>n</code> 的链表，每个节点包含一个额外增加的随机指针 <code>random</code>，该指针可以指向链表中的任何节点或空节点。</p>
<p>构造这个链表的<strong>深拷贝</strong>：复制链表应由 <code>n</code> 个全新节点组成，每个新节点的值等于对应原节点，且 <code>next</code>、<code>random</code> 都指向复制链表中的新节点。<strong>复制链表中的指针均不得指向原链表中的节点</strong>。</p>
<p><code>0 &lt;= n &lt;= 1000</code>，<code>-10<sup>4</sup> &lt;= Node.val &lt;= 10<sup>4</sup></code>，<code>Node.random</code> 为 <code>null</code> 或指向链表中的节点。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：head = [[7,null],[13,0],[11,4],[10,2],[1,0]]</div>
    <div class="example-output">输出：[[7,null],[13,0],[11,4],[10,2],[1,0]]</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：head = [[1,1],[2,1]]</div>
    <div class="example-output">输出：[[1,1],[2,1]]</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：head = [[3,null],[3,0],[3,null]]</div>
    <div class="example-output">输出：[[3,null],[3,0],[3,null]]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>old_to_new</code></td><td>dict[Node→Node]</td><td><b>定义</b>：原节点到新节点的映射表<br><b>维护</b>：第一轮遍历后，表中每个原节点都有唯一对应的新节点<br><b>更新</b>：扫过原节点 <code>cur</code> 时 <code>old_to_new[cur] = Node(cur.val)</code></td></tr>
    <tr><td><code>cur</code></td><td>Node*</td><td><b>定义</b>：当前正在处理的原链表节点<br><b>维护</b>：第一轮建表、第二轮连线时沿 <code>next</code> 从左到右推进<br><b>更新</b>：每轮 <code>cur = cur.next</code></td></tr>
    <tr><td><code>newHead</code></td><td>Node*</td><td><b>定义</b>：复制链表的头节点<br><b>维护</b>：等于 <code>old_to_new[head]</code>（若 <code>head</code> 非空）<br><b>更新</b>：第一轮建表完成后一次性确定，之后只改各节点的 <code>next/random</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力直觉：按顺序复制每个节点的 <code>val</code>，再按索引数组还原 <code>next</code> 与 <code>random</code>——可行但丢失链表结构，且 random 是指针不是下标时不好处理。</p>
<p class="thinking-step">2. 重复在哪里？设 <code>random</code> 指针时，若只知道「原 random 指向谁」，却找不到「新链表里对应的那一个」，就会误指到原节点或重复造节点。</p>
<p class="thinking-step">3. 核心转化：深拷贝的关键不是「复制值」，而是建立<strong>原节点 → 新节点</strong>的一一对应；有了这张表，<code>new.random = old_to_new[old.random]</code> 就能 O(1) 翻译任意 random 关系。</p>
<p class="thinking-step">4. 故拆两轮：第一轮只造节点并登记映射；第二轮遍历原链表，用表给每个新节点接上正确的 <code>next</code> 与 <code>random</code>。</p>
<p class="thinking-step">5. 进阶：可用「穿插复制 + 拆链」做到 O(1) 额外空间，但哈希表两遍写法最不易写错，适合作为变量语义法的标准落码。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>head is None</code>，直接返回 <code>None</code></p>
<p class="code-step">2. 第一轮：<code>cur = head</code>，沿 <code>next</code> 遍历，对每个 <code>cur</code> 执行 <code>old_to_new[cur] = Node(cur.val)</code></p>
<p class="code-step">3. 第二轮：<code>cur = head</code> 再扫一遍，令 <code>old_to_new[cur].next = old_to_new.get(cur.next)</code>（<code>cur.next</code> 为空则 <code>get</code> 得 <code>None</code>）</p>
<p class="code-step">4. 同步设置 <code>old_to_new[cur].random = old_to_new.get(cur.random)</code></p>
<p class="code-step">5. 返回 <code>old_to_new[head]</code></p>""",
        "code_python": """class Solution:
    def copyRandomList(self, head: 'Optional[Node]') -> 'Optional[Node]':
        if not head:
            return None
        old_to_new = {}  # 原节点 -> 复制节点
        cur = head
        while cur:
            old_to_new[cur] = Node(cur.val)
            cur = cur.next
        cur = head
        while cur:
            old_to_new[cur].next = old_to_new.get(cur.next)
            old_to_new[cur].random = old_to_new.get(cur.random)
            cur = cur.next
        return old_to_new[head]""",
        "code_cpp": """class Solution {
public:
    Node* copyRandomList(Node* head) {
        if (!head) return nullptr;
        unordered_map<Node*, Node*> old_to_new;
        for (Node* cur = head; cur; cur = cur->next)
            old_to_new[cur] = new Node(cur->val);
        for (Node* cur = head; cur; cur = cur->next) {
            if (cur->next)
                old_to_new[cur]->next = old_to_new[cur->next];
            else
                old_to_new[cur]->next = nullptr;
            if (cur->random)
                old_to_new[cur]->random = old_to_new[cur->random];
            else
                old_to_new[cur]->random = nullptr;
        }
        return old_to_new[head];
    }
};
// 时间 O(n)，空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 在一轮循环里同时建节点又接 <code>next</code>：<code>cur.next</code> 对应的新节点可能尚未创建，访问 <code>old_to_new[cur.next]</code> 会 KeyError——必须<strong>先全部建档、再统一连线</strong>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 直接把 <code>new.random = old.random</code>：违反题意，新节点仍指向原链表；必须用 <code>old_to_new[old.random]</code> 翻译。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 用 <code>old_to_new[cur.next]</code> 而非 <code>.get(...)</code>：尾节点或 <code>random is null</code> 时应对应 <code>None</code>，不能强取字典键。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空链表</div>
    <code>head = null → null</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单节点 random 为空</div>
    <code>[[7,null]] → [[7,null]]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：random 指回自己</div>
    <code>[[1,1],[2,1]] → 第二个节点的 random 指向第一个复制节点</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：多个节点 val 相同</div>
    <code>[[3,null],[3,0],[3,null]] → 映射按<strong>节点身份</strong>而非 val 区分</code>
</div>""",
    },

    "linked-list-cycle": {
        "type": "链表指针",
        "difficulty": "简单",
        "frontend_id": "141",
        "title": "环形链表",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)（快慢指针；哈希表写法为 O(n)）",
        "description": """<p>给你一个链表的头节点 <code>head</code>，判断链表中是否有环。</p>
<p>如果链表中有某个节点，可以通过连续跟踪 <code>next</code> 指针再次到达，则链表中存在环。评测系统用整数 <code>pos</code> 表示尾结点连回的位置（索引从 0 开始），<strong><code>pos</code> 不作为参数传入</strong>，仅用于构造测试数据。</p>
<p>有环返回 <code>true</code>，否则返回 <code>false</code>。</p>
<p><code>0 &lt;= 节点数 &lt;= 10<sup>4</sup></code>，<code>-10<sup>5</sup> &lt;= Node.val &lt;= 10<sup>5</sup></code>，<code>pos</code> 为 <code>-1</code> 或有效索引。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：head = [3,2,0,-4], pos = 1</div>
    <div class="example-output">输出：true</div>
    <div class="example-explain">尾部连接到第二个节点，形成环。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：head = [1,2], pos = 0</div>
    <div class="example-output">输出：true</div>
    <div class="example-explain">尾部连接到第一个节点。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：head = [1], pos = -1</div>
    <div class="example-output">输出：false</div>
    <div class="example-explain">单节点且 <code>next</code> 为空，无环。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>slow</code></td><td>ListNode*</td><td><b>定义</b>：慢指针，每轮沿 <code>next</code> 走 1 步<br><b>维护</b>：与 <code>fast</code> 同从 <code>head</code> 出发；若有环，二者终将在环内某点相遇<br><b>更新</b>：每轮 <code>slow = slow.next</code></td></tr>
    <tr><td><code>fast</code></td><td>ListNode*</td><td><b>定义</b>：快指针，每轮沿 <code>next</code> 走 2 步<br><b>维护</b>：无环时先到尽头；有环时在环内追上慢指针<br><b>更新</b>：每轮 <code>fast = fast.next.next</code>，且进入循环前需保证 <code>fast</code> 与 <code>fast.next</code> 非空</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：用哈希集合记录「已访问节点」，若下一步落在集合里则有环——时间 O(n)、空间 O(n)，符合题意但进阶要求 O(1) 额外空间。</p>
<p class="thinking-step">2. 重复在哪里？无环链表的节点只会被走一次；有环时从某点起会在环里无限转圈，本质是「是否再次经过同一节点」。</p>
<p class="thinking-step">3. Floyd 判圈：快指针每次走 2 步、慢指针走 1 步。无环时快指针先碰到 <code>null</code>；有环时二者进入环后，快指针像绕操场追人，相对速度为 1，必在某处相遇。</p>
<p class="thinking-step">4. 落码只需在相遇时返回 <code>true</code>；若 <code>fast</code> 走到尽头（或 <code>fast.next</code> 为空）则返回 <code>false</code>。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>head is None</code> 或 <code>head.next is None</code>，直接 <code>return False</code></p>
<p class="code-step">2. <code>slow = fast = head</code></p>
<p class="code-step">3. 循环条件 <code>while fast and fast.next</code>：先推进 <code>slow = slow.next</code>，<code>fast = fast.next.next</code></p>
<p class="code-step">4. 若 <code>slow == fast</code>，返回 <code>True</code></p>
<p class="code-step">5. 循环正常结束返回 <code>False</code></p>""",
        "code_python": """class Solution:
    def hasCycle(self, head: Optional[ListNode]) -> bool:
        if not head or not head.next:
            return False
        slow = fast = head
        while fast and fast.next:
            slow = slow.next
            fast = fast.next.next
            if slow is fast:
                return True
        return False""",
        "code_cpp": """class Solution {
public:
    bool hasCycle(ListNode *head) {
        if (!head || !head->next) return false;
        ListNode* slow = head;
        ListNode* fast = head;
        while (fast && fast->next) {
            slow = slow->next;
            fast = fast->next->next;
            if (slow == fast) return true;
        }
        return false;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 循环写成 <code>while fast</code> 却不判 <code>fast.next</code>：快指针要走两步，在最后一个节点上对空指针取 <code>next</code> 会崩溃——应写 <code>while (fast && fast->next)</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 在移动指针<strong>之前</strong>就判断 <code>slow == fast</code>：初态二者同为 <code>head</code> 会误判有环；应先各走一轮再比较，或在循环内先移动再判相等。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 误以为只有尾连回头才有环：环可在任意位置闭合；判环不依赖 <code>pos</code>，只关心指针是否重复经过同一节点。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空链表</div>
    <code>head = null → false</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单节点无环</div>
    <code>[1], pos = -1 → false</code>（官方示例 3）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：两节点成环</div>
    <code>[1,2], pos = 0 → true</code>（官方示例 2）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：长链尾入环</div>
    <code>[3,2,0,-4], pos = 1 → true</code>（官方示例 1）
</div>""",
    },

    "linked-list-cycle-ii": {
        "type": "链表指针",
        "difficulty": "中等",
        "frontend_id": "142",
        "title": "环形链表 II",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)（Floyd 双指针；哈希表记录已访问节点为 O(n)）",
        "description": """<p>给定一个链表的头节点 <code>head</code>，返回链表<strong>开始入环的第一个节点</strong>；若链表无环，返回 <code>null</code>。</p>
<p>如果链表中有某个节点，可以通过连续跟踪 <code>next</code> 指针再次到达，则链表中存在环。评测系统内部用整数 <code>pos</code> 表示尾结点连回的位置（<strong>索引从 0 开始</strong>）；<code>pos</code> 为 <code>-1</code> 表示无环。<strong>注意：<code>pos</code> 不作为参数传入</strong>，且<strong>不允许修改链表</strong>。</p>
<p><code>0 &lt;= 节点数 &lt;= 10<sup>4</sup></code>，<code>-10<sup>5</sup> &lt;= Node.val &lt;= 10<sup>5</sup></code>，<code>pos</code> 为 <code>-1</code> 或有效索引。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：head = [3,2,0,-4], pos = 1</div>
    <div class="example-output">输出：返回索引为 1 的链表节点</div>
    <div class="example-explain">尾部连接到第二个节点，入环点为值为 <code>2</code> 的节点。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：head = [1,2], pos = 0</div>
    <div class="example-output">输出：返回索引为 0 的链表节点</div>
    <div class="example-explain">尾连回头节点，入环点即 <code>1</code> 所在节点。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：head = [1], pos = -1</div>
    <div class="example-output">输出：返回 null</div>
    <div class="example-explain">单节点且 <code>next</code> 为空，无环。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>slow</code> / <code>fast</code></td><td>ListNode*</td><td><b>定义</b>：第一阶段快慢指针，判环并求相遇点<br><b>维护</b>：<code>slow</code> 每步走 1，<code>fast</code> 每步走 2；无环则 <code>fast</code> 先到尽头<br><b>更新</b>：循环中同步推进；若相遇则说明有环</td></tr>
    <tr><td>相遇点 <code>meet</code></td><td>ListNode*</td><td><b>定义</b>：环内快慢指针第一次重合的节点（某次 <code>slow == fast</code>）<br><b>维护</b>：存在环时必有；数学上距入环点沿环向前的步数，等于从 <code>head</code> 走到入环点的步数<br><b>更新</b>：第一阶段结束时由 <code>slow</code> 与 <code>fast</code> 赋值</td></tr>
    <tr><td>第二阶段 <code>slow</code></td><td>ListNode*</td><td><b>定义</b>：求入环点时，一个指针从 <code>head</code> 出发、另一个从 <code>meet</code> 出发，同步每次走 1 步<br><b>维护</b>：二者相遇的节点即为链表入环的第一个节点<br><b>更新</b>：相遇后置 <code>slow = head</code>（或令 <code>fast = head</code>），再 <code>while (slow != fast) { 同步 next }</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：哈希表记录已访问节点，第一次重复访问的节点即入环点；时间 O(n)、空间 O(n)，可行但进阶要求 O(1) 额外空间。</p>
<p class="thinking-step">2. 重复在哪里？#141 只问有没有环；本题还要<strong>定位入环点</strong>。若已知环长与相遇位置，可回推入环点，但环长未知时不能先扫一圈计数。</p>
<p class="thinking-step">3. 先用 Floyd 判圈得到相遇点；无环则 <code>fast</code> 触达 <code>null</code> 直接返回空。有环时经典结论：设入环前长为 <code>a</code>、相遇点顺时针距入环点为 <code>b</code>、环长 <code>c</code>，则 <code>2(a+b)=a+b+kc</code> ⇒ <code>a ≡ c-b (mod c)</code>，故从 <code>head</code> 走 <code>a</code> 步与从相遇点走 <code>a</code> 步会同时到达入环点。</p>
<p class="thinking-step">4. 落码：阶段一与 #141 相同；相遇后 <code>slow = head</code>，两者同步单步前进直至再次相遇，该节点即答案。</p>
<p class="thinking-step">5. 手推示例 1：<code>[3,2,0,-4]</code> 尾连节点 <code>2</code>，入环点应为第二个节点；阶段二从 <code>head=3</code> 与相遇点同时出发，将在节点 <code>2</code> 汇合。</p>""",
        "code_steps": """<p class="code-step">1. <code>slow = fast = head</code>；<code>while fast and fast.next</code>：快慢推进，若 <code>slow == fast</code> 跳出（有环）</p>
<p class="code-step">2. 若循环因 <code>fast</code> 为空结束，<code>return None</code>（无环）</p>
<p class="code-step">3. <code>slow = head</code>；<code>while slow != fast</code>：二者各走 <code>next</code> 一步</p>
<p class="code-step">4. 返回 <code>slow</code>（与 <code>fast</code> 同指向入环点）</p>""",
        "code_python": """class Solution:
    def detectCycle(self, head: Optional[ListNode]) -> Optional[ListNode]:
        slow = fast = head
        while fast and fast.next:
            slow = slow.next
            fast = fast.next.next
            if slow is fast:
                slow = head
                while slow is not fast:
                    slow = slow.next
                    fast = fast.next
                return slow
        return None""",
        "code_cpp": """class Solution {
public:
    ListNode *detectCycle(ListNode *head) {
        ListNode* slow = head;
        ListNode* fast = head;
        while (fast && fast->next) {
            slow = slow->next;
            fast = fast->next->next;
            if (slow == fast) {
                slow = head;
                while (slow != fast) {
                    slow = slow->next;
                    fast = fast->next;
                }
                return slow;
            }
        }
        return nullptr;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 判环循环条件仍须 <code>fast && fast->next</code>，否则快指针双步会空指针解引用。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 相遇后误把 <code>slow</code> 留在环内、只动 <code>fast</code> 也能做对，但教材写法是 <code>slow = head</code> 再双指针同步走——不要与阶段一的「快慢不等步」混在同一层循环里。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 无环时返回 <code>nullptr</code> / <code>None</code>，不要返回相遇点或 <code>head</code>；#141 返回布尔，本题返回节点引用。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：无环</div>
    <code>[1], pos = -1 → null</code>（官方示例 3）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：整链成环（入环点为头）</div>
    <code>[1,2], pos = 0 → 头节点</code>（官方示例 2）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：长直线后入环</div>
    <code>[3,2,0,-4], pos = 1 → 第二个节点</code>（官方示例 1）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：空链表</div>
    <code>head = null → null</code>
</div>""",
    },

    "reorder-list": {
        "type": "链表指针",
        "difficulty": "中等",
        "frontend_id": "143",
        "title": "重排链表",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)（仅指针操作；若用栈或数组存后半段为 O(n)）",
        "description": """<p>给定单链表 <code>L</code> 的头节点 <code>head</code>。原链表表示为：</p>
<p><code>L<sub>0</sub> → L<sub>1</sub> → … → L<sub>n-1</sub> → L<sub>n</sub></code></p>
<p>请重新排列为：<code>L<sub>0</sub> → L<sub>n</sub> → L<sub>1</sub> → L<sub>n-1</sub> → L<sub>2</sub> → L<sub>n-2</sub> → …</code></p>
<p><strong>不能</strong>只改节点值，须实际调整指针；<strong>原地修改</strong>，不返回新头（头节点位置不变）。</p>
<p>链表长度 <code>[1, 5×10<sup>4</sup>]</code>，<code>1 ≤ node.val ≤ 1000</code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：head = [1,2,3,4]</div>
    <div class="example-output">输出：[1,4,2,3]</div>
    <div class="example-explain"><code>1→4→2→3</code>，首尾向内交替插入。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：head = [1,2,3,4,5]</div>
    <div class="example-output">输出：[1,5,2,4,3]</div>
    <div class="example-explain">中间节点 <code>3</code> 落在新链尾部。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>slow</code> / <code>fast</code></td><td>ListNode*</td><td><b>定义</b>：快慢指针，定位「前半段」最后一个节点（切分点）<br><b>维护</b>：<code>fast</code> 每次走 2 步、<code>slow</code> 走 1 步；循环条件 <code>fast->next && fast->next->next</code> 结束时 <code>slow</code> 恰在前半尾<br><b>更新</b>：循环内同步推进；结束后 <code>slow->next</code> 为后半段头</td></tr>
    <tr><td>后半段头 <code>second</code></td><td>ListNode*</td><td><b>定义</b>：切分后原链表后一半的第一个节点（可能 1 个或若干个）<br><b>维护</b>：保存于 <code>second = slow->next</code> 后执行 <code>slow->next = nullptr</code> 断开，避免合并时走回前段<br><b>更新</b>：断链后对 <code>second</code> 为起点的子链做原地反转，得到 <code>rev</code></td></tr>
    <tr><td>反转后 <code>rev</code>（或迭代中的 <code>prev</code>）</td><td>ListNode*</td><td><b>定义</b>：后半段子链反转后的头节点，值序为 <code>L<sub>n</sub>, L<sub>n-1</sub>, …</code><br><b>维护</b>：经典三指针翻转 <code>prev/cur/nxt</code>；结束时 <code>prev</code> 即 <code>rev</code><br><b>更新</b>：子链长度 ≤ ⌈n/2⌉，总仍为 O(n)</td></tr>
    <tr><td>合并 <code>first</code> / <code>second</code></td><td>ListNode*</td><td><b>定义</b>：<code>first</code> 指向前半段当前「槽位」节点，<code>second</code> 指向已反转后半段待插入的节点<br><b>维护</b>：每轮先接上后半节点，再把原 <code>first->next</code> 接到其后；交替直到后半用尽<br><b>更新</b>：<code>t1=first->next; t2=second->next; first->next=second; second->next=t1; first=t1; second=t2</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：把节点值或节点引用放进数组，按下标重排再串起来——O(n) 时间但 O(n) 额外空间，且不够「链表味」；题目期望 O(1) 空间指针技巧。</p>
<p class="thinking-step">2. 重复在哪里？若从头部反复「找倒数第 k 个」再 splice，每次要扫半条链，整体 O(n²)；真正重复的是「分成前后两半、后半倒序、再拉链」这三步固定模式，每步只扫一遍。</p>
<p class="thinking-step">3. 观察目标形态：总是从两端向中间收拢。自然想法——<strong>前半保持原序</strong>、<strong>后半反序</strong>，再像拉链那样每次取前半 1 个、后半 1 个。例 <code>[1,2,3,4,5]</code> 拆成 <code>[1,2,3]</code> 与 <code>[4,5]</code>，后半反为 <code>[5,4]</code>，合并得 <code>1,5,2,4,3</code>。</p>
<p class="thinking-step">4. 找中点：与「删除链表中点」同型快慢针；注意奇偶长时 <code>slow</code> 停在前半尾巴（奇数时中间节点留在前半，合并后自然落在末尾）。</p>
<p class="thinking-step">5. 合并时须先缓存 <code>first->next</code> 与 <code>second->next</code> 再改链，否则后半的下一次起点被覆盖。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>head</code> 为空或单节点，直接返回</p>
<p class="code-step">2. 快慢找中：<code>slow=fast=head</code>，<code>while (fast->next && fast->next->next)</code> 推进</p>
<p class="code-step">3. <code>second = slow->next</code>，<code>slow->next = nullptr</code> 截断</p>
<p class="code-step">4. 反转以 <code>second</code> 开头的子链，得到头 <code>rev</code></p>
<p class="code-step">5. <code>first=head</code>，<code>second=rev</code>；<code>while (second)</code> 交替拉链更新指针</p>""",
        "code_python": """class Solution:
    def reorderList(self, head: Optional[ListNode]) -> None:
        if not head or not head.next:
            return
        slow, fast = head, head
        while fast.next and fast.next.next:
            slow = slow.next
            fast = fast.next.next
        second = slow.next
        slow.next = None
        prev = None
        while second:
            nxt = second.next
            second.next = prev
            prev = second
            second = nxt
        first, second = head, prev
        while second:
            t1, t2 = first.next, second.next
            first.next = second
            second.next = t1
            first, second = t1, t2""",
        "code_cpp": """class Solution {
public:
    void reorderList(ListNode* head) {
        if (!head || !head->next) return;
        ListNode* slow = head;
        ListNode* fast = head;
        while (fast->next && fast->next->next) {
            slow = slow->next;
            fast = fast->next->next;
        }
        ListNode* second = slow->next;
        slow->next = nullptr;
        ListNode* prev = nullptr;
        while (second) {
            ListNode* nxt = second->next;
            second->next = prev;
            prev = second;
            second = nxt;
        }
        ListNode* first = head;
        second = prev;
        while (second) {
            ListNode* t1 = first->next;
            ListNode* t2 = second->next;
            first->next = second;
            second->next = t1;
            first = t1;
            second = t2;
        }
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 切分后忘记 <code>slow->next = nullptr</code>：前半尾仍指向旧后半，反转或合并时会形成环或错乱。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 合并时直接 <code>first->next = second</code> 而未保存 <code>first->next</code>，下一半段起点丢失，链被截断。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 找中点循环条件写成 <code>while (fast && fast->next)</code> 时，偶数长度下 <code>slow</code> 会落在左中点而非前半末尾，仍可工作但需与「谁保留中间节点」一致；推荐 <code>fast->next && fast->next->next</code> 使奇数链中间点留在前半。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：两节点</div>
    <code>[1,2] → [1,2]</code>（交替即原序）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：偶数官方样例</div>
    <code>[1,2,3,4] → [1,4,2,3]</code>（示例 1）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：奇数官方样例</div>
    <code>[1,2,3,4,5] → [1,5,2,4,3]</code>（示例 2，<code>3</code> 在末尾）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：单节点</div>
    <code>[1] → [1]</code>（应立即返回）
</div>""",
    },

    "insertion-sort-list": {
        "type": "链表指针",
        "difficulty": "中等",
        "frontend_id": "147",
        "title": "对链表进行插入排序",
        "time_complexity": "O(n²)（最坏每条插入扫已排序段）",
        "space_complexity": "O(1)（仅指针操作）",
        "description": """<p>给定单个链表的头 <code>head</code>，使用 <strong>插入排序</strong> 对链表排序，并返回排序后链表的头。</p>
<p>插入排序每次从待排区间取一个节点，在已排序子链中找到合适位置插入。链表上不能随机访问，只能从头指针沿 <code>next</code> 扫描定位。</p>
<p>节点数 <code>[1, 5000]</code>，<code>-5000 ≤ Node.val ≤ 5000</code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：head = [4,2,1,3]</div>
    <div class="example-output">输出：[1,2,3,4]</div>
    <div class="example-explain">依次把 <code>2,1,3</code> 插入已排序前缀，得升序链。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：head = [-1,5,3,4,0]</div>
    <div class="example-output">输出：[-1,0,3,4,5]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>dummy</code></td><td>ListNode*</td><td><b>定义</b>：哑节点，其 <code>next</code> 指向已排序子链的表头，初值为空链<br><b>维护</b>：始终位于「逻辑表头」之前，方便在头前插入更小节点<br><b>更新</b>：仅初始化一次；结束时 <code>dummy->next</code> 即答案</td></tr>
    <tr><td><code>cur</code></td><td>ListNode*</td><td><b>定义</b>：当前从原链「待排序区间」取出的节点，本轮要插入已排序段<br><b>维护</b>：处理完一轮后沿原链的 <code>next</code> 前进到下一个待插节点<br><b>更新</b>：插入前缓存 <code>nxt = cur->next</code>，插完令 <code>cur = nxt</code></td></tr>
    <tr><td><code>prev</code></td><td>ListNode*</td><td><b>定义</b>：在已排序子链上扫描时，<strong>待插入位置的前驱</strong>（满足 <code>prev->next</code> 为第一个 <code>≥ cur->val</code> 的节点，或遍历到尾）<br><b>维护</b>：从 <code>dummy</code> 出发，只要 <code>prev->next</code> 存在且 <code>prev->next->val &lt; cur->val</code> 就后移<br><b>更新</b>：每轮插入前重新从 <code>dummy</code> 扫到位；插入后不再用旧 <code>prev</code> 指向下个 <code>cur</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力直观：把节点值拷到数组，数组做插入排序再建新链——O(n²) 时间且 O(n) 额外空间，没利用链表结构。</p>
<p class="thinking-step">2. 重复在哪里？每取一个新节点，都要在「已排好的一段」里从头找插入点，内层扫描与前面几轮类似，是插入排序固有的 O(n²)，但应用指针就地 splice，可做到 O(1) 额外空间。</p>
<p class="thinking-step">3. 维护两条逻辑区间：左侧（经 <code>dummy</code> 连接）为升序已排序前缀，<code>cur</code> 起为尚未处理的尾巴。第一轮把首元视为已排序，<code>cur</code> 从第二个节点开始亦可；统一写法是从头取每个节点插入空「已排序链」。</p>
<p class="thinking-step">4. 在已排序段找位置：令 <code>prev = dummy</code>，当 <code>prev->next</code> 存在且其值严格小于 <code>cur->val</code> 时 <code>prev = prev->next</code>，停下的位置即插入点前驱。把 <code>cur</code> 摘下：<code>cur->next = prev->next</code>，<code>prev->next = cur</code>。</p>
<p class="thinking-step">5. 手推 <code>[4,2,1,3]</code>：插 4 得 <code>4</code>；插 2 到 4 前得 <code>2→4</code>；插 1 到最前得 <code>1→2→4</code>；插 3 到 2 与 4 之间得 <code>1→2→3→4</code>。</p>""",
        "code_steps": """<p class="code-step">1. 初始化哑节点 <code>dummy</code>，<code>cur = head</code></p>
<p class="code-step">2. <code>while (cur)</code>：保存 <code>nxt = cur->next</code></p>
<p class="code-step">3. <code>prev = dummy</code>；<code>while (prev->next && prev->next->val &lt; cur->val)</code> 后移 <code>prev</code></p>
<p class="code-step">4. 指针插入：<code>cur->next = prev->next</code>，<code>prev->next = cur</code></p>
<p class="code-step">5. <code>cur = nxt</code>，继续；返回 <code>dummy->next</code></p>""",
        "code_python": """class Solution:
    def insertionSortList(self, head: Optional[ListNode]) -> Optional[ListNode]:
        dummy = ListNode(0)
        cur = head
        while cur:
            nxt = cur.next
            prev = dummy
            while prev.next and prev.next.val < cur.val:
                prev = prev.next
            cur.next = prev.next
            prev.next = cur
            cur = nxt
        return dummy.next""",
        "code_cpp": """class Solution {
public:
    ListNode* insertionSortList(ListNode* head) {
        ListNode dummy(0);
        ListNode* cur = head;
        while (cur) {
            ListNode* nxt = cur->next;
            ListNode* prev = &dummy;
            while (prev->next && prev->next->val < cur->val) {
                prev = prev->next;
            }
            cur->next = prev->next;
            prev->next = cur;
            cur = nxt;
        }
        return dummy.next;
    }
};
// 时间 O(n²)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 插入前未保存 <code>cur->next</code>：改链后待排序区间的后继丢失，链表被截断。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 内层循环用 <code>&lt;=</code> 导致相同值节点相对顺序被打乱：本题要求稳定升序可接受任意相等次序，但习惯上仍用 <code>&lt;</code> 找「第一个不小于 cur」的位置。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 没有哑节点时在已排序链 <strong>表头前</strong> 插入更小节点要单独特判；<code>dummy</code> 可统一处理。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单节点</div>
    <code>[5] → [5]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：已有序</div>
    <code>[1,2,3] → [1,2,3]</code>（内层循环少移动）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：逆序</div>
    <code>[3,2,1] → [1,2,3]</code>（最坏每轮扫满已排序段）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：含负数</div>
    <code>[-1,5,3,4,0] → [-1,0,3,4,5]</code>（示例 2）
</div>""",
    },

    "sort-list": {
        "type": "链表指针",
        "difficulty": "中等",
        "frontend_id": "148",
        "title": "排序链表",
        "time_complexity": "O(n log n)（归并：每层 O(n)，共 log n 层）",
        "space_complexity": "O(log n)（递归栈深度；自底向上归并可 O(1) 额外空间）",
        "description": """<p>给你链表的头结点 <code>head</code>，请将其按 <strong>升序</strong> 排列并返回排序后的链表。</p>
<p>进阶要求在 <code>O(n log n)</code> 时间内完成。链表无法随机访问，数组式快速排序 partition 不便；<strong>归并排序</strong>「找中点切分 → 递归排序两半 → 双路归并」是经典解法，与 #21 合并有序链表、#147 插入排序形成对比。</p>
<p>节点数 <code>[0, 5×10⁴]</code>，<code>-10⁵ ≤ Node.val ≤ 10⁵</code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：head = [4,2,1,3]</div>
    <div class="example-output">输出：[1,2,3,4]</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：head = [-1,5,3,4,0]</div>
    <div class="example-output">输出：[-1,0,3,4,5]</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：head = []</div>
    <div class="example-output">输出：[]</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>slow / fast</code></td><td>ListNode*</td><td><b>定义</b>：快慢指针，<code>fast</code> 每次走两步、<code>slow</code> 走一步，用于定位<strong>第一段的中点偏左前驱</strong><br><b>维护</b>：循环条件 <code>fast && fast->next</code>，停时 <code>slow</code> 指向左半段的尾节点<br><b>更新</b>：切分前令 <code>slow->next = nullptr</code>，右半段头为原 <code>slow->next</code>（需先缓存）</td></tr>
    <tr><td><code>left / right</code></td><td>ListNode*</td><td><b>定义</b>：当前区间切分后的左、右子链表头，分别递归 <code>sortList</code> 得到升序头<br><b>维护</b>：子问题与整题同型，规模约减半，满足归并排序分治<br><b>更新</b>：递归返回后与 <code>merge</code> 合成一根有序链</td></tr>
    <tr><td><code>dummy / tail</code>（归并）</td><td>ListNode*</td><td><b>定义</b>：与 #21 相同，<code>dummy</code> 为归并结果哨兵，<code>tail</code>（或 <code>curr</code>）指向已拼好的尾节点<br><b>维护</b>：比较 <code>l1</code>/<code>l2</code> 头值取较小接在 <code>tail.next</code>，指针前移<br><b>更新</b>：一方耗尽后把另一方剩余段一次性接到 <code>tail.next</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：把所有值放进数组排序，再按序建新链——O(n log n) 时间但 O(n) 额外空间，且没利用「已链式存储」只须改 <code>next</code> 的特点。</p>
<p class="thinking-step">2. 重复在哪里？#147 插入排序链表是 O(n²)；要满足进阶 O(n log n)，需要把区间<strong>对半分</strong>后子问题同型——这和数组归并排序一样，只不过切分要靠快慢指针找中点。</p>
<p class="thinking-step">3. 自顶向下：<code>head</code> 为空或单节点直接返回；否则快慢找中点，<strong>断开</strong> 左尾与右头，递归排序左右，再用 #21 的双指针归并拼成一根链。</p>
<p class="thinking-step">4. 手推 <code>[4,2,1,3]</code>：切 <code>[4,2]</code> 与 <code>[1,3]</code>；左再切为 <code>[4],[2]</code> 排序归并得 <code>2→4</code>，右得 <code>1→3</code>；最后归并 <code>1→2→3→4</code>。</p>
<p class="thinking-step">5. 复杂度：每层归并扫完当前所有节点 O(n)，递归深度 O(log n)，总时间 O(n log n)；递归栈 O(log n)。自底向上按段长 1,2,4… 归并可把额外空间压到 O(1)，但实现更长，面试手写以上分治即可。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>!head || !head->next</code>，返回 <code>head</code></p>
<p class="code-step">2. 快慢指针找中点 <code>slow</code>，缓存 <code>mid = slow->next</code>，<code>slow->next = nullptr</code> 切断</p>
<p class="code-step">3. <code>left = sortList(head)</code>，<code>right = sortList(mid)</code></p>
<p class="code-step">4. 调用 <code>merge(left, right)</code>：哑节点 + 双指针比较接链，余段一次挂上</p>
<p class="code-step">5. 返回归并后的头 <code>dummy.next</code></p>""",
        "code_python": """class Solution:
    def sortList(self, head: Optional[ListNode]) -> Optional[ListNode]:
        if not head or not head.next:
            return head

        slow, fast = head, head.next
        while fast and fast.next:
            slow = slow.next
            fast = fast.next.next

        mid = slow.next
        slow.next = None

        left = self.sortList(head)
        right = self.sortList(mid)
        return self._merge(left, right)

    def _merge(self, l1: Optional[ListNode], l2: Optional[ListNode]) -> Optional[ListNode]:
        dummy = ListNode(0)
        tail = dummy
        while l1 and l2:
            if l1.val <= l2.val:
                tail.next = l1
                l1 = l1.next
            else:
                tail.next = l2
                l2 = l2.next
            tail = tail.next
        tail.next = l1 or l2
        return dummy.next""",
        "code_cpp": """class Solution {
public:
    ListNode* sortList(ListNode* head) {
        if (!head || !head->next) return head;

        ListNode* slow = head;
        ListNode* fast = head->next;
        while (fast && fast->next) {
            slow = slow->next;
            fast = fast->next->next;
        }
        ListNode* mid = slow->next;
        slow->next = nullptr;

        ListNode* left = sortList(head);
        ListNode* right = sortList(mid);
        return mergeTwo(left, right);
    }

    ListNode* mergeTwo(ListNode* l1, ListNode* l2) {
        ListNode dummy(0);
        ListNode* tail = &dummy;
        while (l1 && l2) {
            if (l1->val <= l2->val) {
                tail->next = l1;
                l1 = l1->next;
            } else {
                tail->next = l2;
                l2 = l2->next;
            }
            tail = tail->next;
        }
        tail->next = l1 ? l1 : l2;
        return dummy.next;
    }
};
// 时间 O(n log n)，空间 O(log n) 递归栈""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 切分时未将 <code>slow->next</code> 置空：左右子链仍相连，递归会重复处理节点甚至死循环。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 快慢指针写法不当导致无法均分：常见写法令初始 <code>fast = head->next</code> 且条件 <code>fast && fast->next</code>，保证两节点时切成单点 + 单点；若从同一头出发且忘记断链，中点会偏右或整体不切断。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 归并后未前进 <code>tail</code>，或与 #147 混淆用 O(n²) 插入排序硬撑大数据 —— 会 TLE。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：空链</div>
    <code>[] → []</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单节点</div>
    <code>[1] → [1]</code>（立即返回，不进入切分）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：两节点</div>
    <code>[2,1] → [1,2]</code>（最小非平凡切分 + 一次归并）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：已有序</div>
    <code>[1,2,3,4] → [1,2,3,4]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：全相同值</div>
    <code>[5,5,5] → [5,5,5]</code>（归并时 <code>&lt;=</code> 取左即可）
</div>""",
    },

    "max-points-on-a-line": {
        "type": "数学模拟",
        "difficulty": "困难",
        "frontend_id": "149",
        "title": "直线上最多的点数",
        "time_complexity": "O(n²)（固定锚点 i，与其余每个点配对统计斜率）",
        "space_complexity": "O(n)（每个锚点一张斜率频次哈希表，规模 O(n)）",
        "description": """<p>给你一个数组 <code>points</code>，其中 <code>points[i] = [xᵢ, yᵢ]</code> 表示 X-Y 平面上的一个点。求<strong>最多有多少个点在同一条直线上</strong>。</p>
<p>点两两不同，但多条直线可以交于同一点。浮点数斜率在整数坐标下易精度翻车，标准做法是看相对锚点的向量 <code>(dx, dy)</code>，用<strong>最大公约数</strong>约成最简整数方向，再用哈希表计数。</p>
<p><code>1 ≤ points.length ≤ 300</code>，<code>-10⁴ ≤ xᵢ, yᵢ ≤ 10⁴</code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：points = [[1,1],[2,2],[3,3]]</div>
    <div class="example-output">输出：3</div>
    <div class="example-explain">三点共线 y = x。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：points = [[1,1],[3,2],[5,3],[4,1],[2,3],[1,4]]</div>
    <div class="example-output">输出：4</div>
    <div class="example-explain">例如过 (1,1) 与 (3,2)、(5,3) 等四点的直线。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>i / (x1,y1)</code></td><td>int / pair</td><td><b>定义</b>：外层枚举的<strong>锚点</strong>下标及其坐标，视作「过该点的直线」由方向向量唯一确定（除竖直线需单独规范化）<br><b>维护</b>：对每个 <code>i</code> 独立做一次统计，内层只考察 <code>j &gt; i</code> 的点，避免重复计数同一无序对<br><b>更新</b>：<code>i</code> 从 0 增至 <code>n-1</code>，每轮重置斜率表</td></tr>
    <tr><td><code>slope_count</code></td><td>map → int</td><td><b>定义</b>：键为约分并<strong>符号规范化</strong>后的方向 <code>(dx, dy)</code>，值为与锚点同斜率（共线）的已数点数<br><b>维护</b>：每轮锚点 <code>i</code> 新建空表；竖线、水平线也映射为确定的整数键，不用 <code>double</code><br><b>更新</b>：算 <code>dx = x2-x1, dy = y2-y1</code>，<code>g = gcd(|dx|,|dy|)</code> 约分后统一符号规则再 <code>++</code></td></tr>
    <tr><td><code>duplicate</code></td><td>int</td><td><b>定义</b>：与当前锚点<strong>坐标完全相同</strong>的其它点个数（题目保证点互异，仅当数据放宽或自测重复点才出现；逻辑上锚点与重合点必共线）<br><b>维护</b>：内层若 <code>(x1,y1)==(x2,y2)</code> 则 <code>duplicate++</code>，不参与斜率键<br><b>更新</b>：该锚点直线最多点数 = <code>max(slope_count) + duplicate + 1</code>（+1 为锚点本身）</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：枚举直线上任意两点定线，再 O(n) 数第三点是否共线——点对 O(n²)、每种线再扫全员，总体 O(n³)，<code>n=300</code> 约 2700 万量级，边界上偏紧。</p>
<p class="thinking-step">2. 重复在哪里？同一条直线被不同的点对重复「定义」多次；更干净的做法是<strong>固定一个锚点</strong>，只问「过锚点、方向为 v 的直线上有几个点」——每个其它点与锚点确定唯一方向。</p>
<p class="thinking-step">3. 优化：外层锚点 <code>i</code>，内层用哈希表统计方向向量频次；斜率用 <code>dy/dx</code> 的浮点会错（如 <code>1/3</code>），改用 <code>(dx, dy)</code> 经 gcd 最简表示，并规定符号使 <code>(2,4)</code> 与 <code>(1,2)</code> 同键。</p>
<p class="thinking-step">4. 手推 [[1,1],[2,2],[3,3]]：锚 (1,1) 时方向 (1,1) 出现 2 次 → 该线 3 点；全局答案 3。</p>
<p class="thinking-step">5. 特例：<code>n≤2</code> 直接返回 <code>n</code>；仅一个锚点时斜率表可为空，此时该点单独成线 1 点，勿用 <code>max(empty)</code> 崩掉。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>n ≤ 2</code>，返回 <code>n</code></p>
<p class="code-step">2. 外层 <code>i</code>：取 <code>(x1,y1)</code>，清空 <code>slope_count</code>，<code>duplicate=0</code></p>
<p class="code-step">3. 内层 <code>j&gt;i</code>：坐标相同则 <code>duplicate++</code>；否则算 <code>dx,dy</code>，gcd 约分，按约定翻转符号使键唯一</p>
<p class="code-step">4. <code>slope_count[key]++</code>；本轮候选 <code>= max(slope_count 值, 0) + duplicate + 1</code></p>
<p class="code-step">5. 更新全局最大值并返回</p>""",
        "code_python": """class Solution:
    def maxPoints(self, points: List[List[int]]) -> int:
        from math import gcd
        n = len(points)
        if n <= 2:
            return n

        def norm(dx: int, dy: int) -> tuple[int, int]:
            if dx == 0:
                return (0, 1 if dy > 0 else -1)
            if dy == 0:
                return (1 if dx > 0 else -1, 0)
            g = gcd(abs(dx), abs(dy))
            dx //= g
            dy //= g
            if dx < 0:
                dx, dy = -dx, -dy
            return (dx, dy)

        ans = 0
        for i in range(n):
            x1, y1 = points[i]
            slope_count: dict[tuple[int, int], int] = {}
            duplicate = 0
            for j in range(i + 1, n):
                x2, y2 = points[j]
                if x1 == x2 and y1 == y2:
                    duplicate += 1
                    continue
                key = norm(x2 - x1, y2 - y1)
                slope_count[key] = slope_count.get(key, 0) + 1
            best = max(slope_count.values()) if slope_count else 0
            ans = max(ans, best + duplicate + 1)
        return ans""",
        "code_cpp": """class Solution {
public:
    int maxPoints(vector<vector<int>>& points) {
        int n = points.size();
        if (n <= 2) return n;

        auto norm = [](long long dx, long long dy) -> pair<long long, long long> {
            if (dx == 0) return {0, dy > 0 ? 1 : -1};
            if (dy == 0) return {dx > 0 ? 1 : -1, 0};
            long long g = std::gcd(std::llabs(dx), std::llabs(dy));
            dx /= g;
            dy /= g;
            if (dx < 0) {
                dx = -dx;
                dy = -dy;
            }
            return {dx, dy};
        };

        int ans = 0;
        for (int i = 0; i < n; ++i) {
            int x1 = points[i][0], y1 = points[i][1];
            unordered_map<long long, int> cnt;
            int duplicate = 0;
            for (int j = i + 1; j < n; ++j) {
                int x2 = points[j][0], y2 = points[j][1];
                if (x1 == x2 && y1 == y2) {
                    ++duplicate;
                    continue;
                }
                auto [dx, dy] = norm((long long)x2 - x1, (long long)y2 - y1);
                long long key = dx * 100000LL + dy; // n≤300 下方向数量有限，可打包成键
                cnt[key]++;
            }
            int best = 0;
            for (const auto& p : cnt) best = max(best, p.second);
            ans = max(ans, best + duplicate + 1);
        }
        return ans;
    }
};
// 时间 O(n²)，空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 用浮点斜率 <code>(y2-y1)/(x2-x1)</code>：大坐标或近垂直时精度丢失，不同共线点被判成不同斜率。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 约分后未统一符号：<code>(1,2)</code> 与 <code>(-1,-2)</code> 应是同方向；常见规则是令 <code>dx&gt;0</code>，或 <code>dx==0</code> 时固定 <code>dy&gt;0</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> <code>slope_count</code> 为空时直接 <code>max(...)</code> 抛错；或与锚点重合点未计入，少算「重合多点共线」情形。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：两个点</div>
    <code>[[0,0],[1,1]] → 2</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单点</div>
    <code>[[0,0]] → 1</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：全体共线</div>
    <code>[[1,1],[2,2],[3,3]] → 3</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：竖直线</div>
    <code>[[0,0],[0,1],[0,2]] → 3</code>（<code>dx=0</code>，键应为统一的竖直方向）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：多线交会</div>
    <code>示例 2 → 4</code>（答案为某条线点数，不是「覆盖所有点的线数」）
</div>""",
    },

    "evaluate-reverse-polish-notation": {
        "type": "栈",
        "difficulty": "中等",
        "frontend_id": "150",
        "title": "逆波兰表达式求值",
        "time_complexity": "O(n)（每个 token 入栈或弹栈常数次）",
        "space_complexity": "O(n)（栈中最多同时存约一半 token 为操作数）",
        "description": """<p>给你一个字符串数组 <code>tokens</code>，表示一个根据<strong>逆波兰表示法</strong>（后缀表达式）书写的算术表达式。请你计算该表达式并返回整数结果。</p>
<p><strong>规则摘要：</strong></p>
<ul>
<li>有效算符为 <code>'+'</code>、<code>'-'</code>、<code>'*'</code>、<code>'/'</code>。</li>
<li>每个操作数可以是整数或另一个子表达式的结果。</li>
<li>两整数相除<strong>向零截断</strong>（与 C/Java 一致，注意 Python 的 <code>//</code> 是向负无穷取整）。</li>
<li>保证输入合法、无除零，结果与中间值可用 32 位有符号整数表示。</li>
</ul>
<p><code>1 ≤ tokens.length ≤ 10⁴</code>，操作数为 <code>[-200, 200]</code> 内整数或上述四种算符。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：tokens = ["2","1","+","3","*"]</div>
    <div class="example-output">输出：9</div>
    <div class="example-explain">对应中缀 <code>(2 + 1) × 3 = 9</code>：先算 <code>2+1=3</code> 入栈，再 <code>3×3=9</code>。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：tokens = ["4","13","5","/","+"]</div>
    <div class="example-output">输出：6</div>
    <div class="example-explain"><code>13/5=2</code>（向零截断），<code>4+2=6</code>。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：tokens = ["10","6","9","3","+","-11","*","/","*","17","+","5","+"]</div>
    <div class="example-output">输出：22</div>
    <div class="example-explain">多层嵌套后缀表达式，按从左到右扫描、遇算符用栈顶两个操作数即可逐步归约。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>stk</code></td><td>list[int] / stack</td><td><b>定义</b>：已扫描前缀中<strong>尚未被算符合并</strong>的整数结果，栈顶为「最近就绪」的操作数<br><b>维护</b>：从左到右读 <code>tokens</code>，任意时刻栈内序列对应后缀式中「待参与下一次二元运算」的若干值<br><b>更新</b>：遇数字 <code>push</code>；遇算符 <code>pop</code> 右操作数再 <code>pop</code> 左操作数，算完再 <code>push</code> 结果</td></tr>
    <tr><td><code>tok</code></td><td>str</td><td><b>定义</b>：当前处理的单个 token，要么是四位算符之一，要么是整数字面量<br><b>维护</b>：按题意只需区分「是不是算符」：算符集合固定为四个单字符字符串<br><b>更新</b>：for 循环每轮取下一个 <code>tok</code></td></tr>
    <tr><td><code>a, b</code></td><td>int</td><td><b>定义</b>：二元运算的左、右操作数；<strong>第一次弹出为右操作数、第二次为左</strong>（后缀式中先出现的操作数在栈中更深）<br><b>维护</b>：仅在对算符分支内临时使用，用完即丢弃<br><b>更新</b>：<code>b = stk.pop(); a = stk.pop()</code> 后按 <code>tok</code> 计算 <code>a op b</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：每遇到一个算符，试图在已读序列里配对最近两个「子表达式」——后缀式没有括号，硬找配对边界等价于反复解析子树，实现像迷你编译器，小题大做。</p>
<p class="thinking-step">2. 题目提示的关键：逆波兰式<strong>从左到右扫描</strong>即可；每算完一个子式，它的值就变成了后续算符的操作数——只剩「暂存若干中间整数」的需求，后进先出，就是栈。</p>
<p class="thinking-step">3. 数字入栈；算符则弹出栈顶作右、再弹作左（顺序反了会变成 <code>1-2</code> 算成 <code>2-1</code>）；加减乘直接用；除法必须<strong>向零截断</strong>，Python 里用 <code>int(a/b)</code> 或 C 语义除法，不要用对负数会错的 <code>//</code>。</p>
<p class="thinking-step">4. 手推 <code>["2","1","+","3","*"]</code>：栈 <code>[2]→[2,1]→[3]→[3,3]→[9]</code>，结束时栈恰剩一个数。</p>
<p class="thinking-step">5. 合法输入保证最后一次运算后栈大小为 1，答案即 <code>stk[0]</code> 或 <code>stk.pop()</code>。每个 token O(1)，总长 O(n)。</p>""",
        "code_steps": """<p class="code-step">1. 初始化空栈 <code>stk = []</code></p>
<p class="code-step">2. 遍历每个 <code>tok</code>：若在 <code>+-*/</code> 中，则 <code>b = stk.pop(); a = stk.pop()</code>，按算符算 <code>res</code> 并 <code>stk.append(res)</code></p>
<p class="code-step">3. 否则将 <code>tok</code> 转为整数 <code>stk.append(int(tok))</code></p>
<p class="code-step">4. 除法分支：<code>int(a / b)</code>（向零截断），勿用 Python <code>//</code> 处理负数情形</p>
<p class="code-step">5. 返回 <code>stk[-1]</code></p>""",
        "code_python": """class Solution:
    def evalRPN(self, tokens: list[str]) -> int:
        stk: list[int] = []
        ops = {"+", "-", "*", "/"}
        for tok in tokens:
            if tok in ops:
                b = stk.pop()
                a = stk.pop()
                if tok == "+":
                    stk.append(a + b)
                elif tok == "-":
                    stk.append(a - b)
                elif tok == "*":
                    stk.append(a * b)
                else:
                    stk.append(int(a / b))  # 向零截断
            else:
                stk.append(int(tok))
        return stk[-1]""",
        "code_cpp": """class Solution {
public:
    int evalRPN(vector<string>& tokens) {
        vector<int> stk;
        for (const string& tok : tokens) {
            if (tok.size() == 1 && (tok[0] == '+' || tok[0] == '-' || tok[0] == '*' || tok[0] == '/')) {
                int b = stk.back(); stk.pop_back();
                int a = stk.back(); stk.pop_back();
                switch (tok[0]) {
                    case '+': stk.push_back(a + b); break;
                    case '-': stk.push_back(a - b); break;
                    case '*': stk.push_back(a * b); break;
                    default:  stk.push_back(a / b); break; // C++ 整数除向零截断
                }
            } else {
                stk.push_back(stoi(tok));
            }
        }
        return stk.back();
    }
};
// 时间 O(n)，空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 弹出顺序反了：必须先弹 <code>b</code> 再弹 <code>a</code>，计算 <code>a - b</code>、<code>a / b</code>，否则减法除法结果对调。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> Python 用 <code>a // b</code> 处理负数除法（如 <code>-7/3</code>）会得到 <code>-3</code>，题目要求向零截断应为 <code>-2</code>，应写 <code>int(a / b)</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 把负数 token 误判为算符：应靠「是否在四个算符集合中」或「能否解析为整数」区分，不要仅凭首字符是 <code>-</code> 就当地运算符（本题数字范围含负数）。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单个数字</div>
    <code>["42"] → 42</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：向零截断除法</div>
    <code>["7","-3","/"] → -2</code>（不是 <code>-3</code>）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：负数操作数</div>
    <code>["-11","+","1","-","2","+","-12","*"]</code> 等含负数字面量的合法序列
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：连续运算</div>
    <code>["2","1","+","3","*"] → 9</code>（验证栈在乘法前只剩一个中间结果 3）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：长链式</div>
    <code>示例 3</code>（多轮 pop/push 后栈深仍由表达式结构决定，最终栈长为 1）
</div>""",
    },

    "reverse-words-in-a-string": {
        "type": "双指针",
        "difficulty": "中等",
        "frontend_id": "151",
        "title": "反转字符串中的单词",
        "time_complexity": "O(n)（每个字符最多被左右扫描指针各访问常数次）",
        "space_complexity": "O(n)（存放各单词子串的列表；若只求正确性可用 split 同样量级）",
        "description": """<p>给你一个字符串 <code>s</code>，请你反转字符串中 <strong>单词</strong> 的顺序。</p>
<p><strong>单词</strong> 是由非空格字符组成的字符串；输入中单词由至少一个空格分隔，但可能含前导、尾随或单词间的多个空格。返回单词顺序颠倒后、单词之间仅用<strong>单个空格</strong>连接的结果，且不含多余空格。</p>
<p><code>1 ≤ s.length ≤ 10⁴</code>，<code>s</code> 含英文字母、数字与空格 <code>' '</code>，且至少存在一个单词。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：s = "the sky is blue"</div>
    <div class="example-output">输出："blue is sky the"</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：s = "  hello world  "</div>
    <div class="example-output">输出："world hello"</div>
    <div class="example-explain">结果不能含前导或尾随空格。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：s = "a good   example"</div>
    <div class="example-output">输出："example good a"</div>
    <div class="example-explain">单词间多空格在输出中归一为单个空格。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：从字符串<strong>右端向左</strong>扫描的主指针，指向当前待处理字符<br><b>维护</b>：初值 <code>len(s)-1</code>，单调递减；每提取完一个单词后落在该单词左侧的空格或 <code>-1</code><br><b>更新</b>：先跳过空格段 <code>while s[i]==' ': i--</code>；定位单词右端后，再配合 <code>j</code> 左扩取子串，最后 <code>i = j</code></td></tr>
    <tr><td><code>j</code></td><td>int</td><td><b>定义</b>：当前单词的<strong>左边界</strong>（含），与 <code>i</code> 一起框出 <code>s[j:i+1]</code><br><b>维护</b>：在 <code>i</code> 已停在某个非空格字符（单词最右字符）时，从 <code>i</code> 继续向左直到遇到空格或出界<br><b>更新</b>：<code>j</code> 停在下个空格右侧的下一位置，单词为 <code>s[j+1:i+1]</code>（或循环写法中 <code>j</code> 为左端下标）</td></tr>
    <tr><td><code>words</code></td><td>list[str]</td><td><b>定义</b>：按<strong>从右到左</strong>出现顺序收集的单词列表，天然已是题目要求的逆序<br><b>维护</b>：每发现一个完整单词就 <code>append</code> 一次；扫描结束时含全部单词<br><b>更新</b>：提取子串后 <code>words.append(...)</code>，最终 <code>' '.join(words)</code> 即答案（相邻词间自动单空格）</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：不断找「下一个空格位置」切出最右侧单词拼到答案里，再在剩余前缀里重复——要自己维护「剩余串」、多次拷贝子串，实现笨重且仍为 O(n²) 级别的拼接开销。</p>
<p class="thinking-step">2. 想到 <code>split</code> + <code>reverse</code> + <code>join</code>：Python 里 <code>' '.join(s.split()[::-1])</code> 一行即过；但 <code>split(' ')</code> 会在连续空格处产生空串，且从左扫时「多余空格」处理容易绕，和「最后一个单词的长度」那题对比，<strong>从右往左</strong>扫更统一。</p>
<p class="thinking-step">3. 关键观察：只需按<strong>逆序输出单词</strong>，不必真在原串上挪动字符（进阶 O(1) 额外空间要先整体反转再逐词反转，另题）。用右指针跳过尾部空格，再向左数完一整段字母，就得到「原串里从右数第 k 个单词」。</p>
<p class="thinking-step">4. 手推 <code>"  hello world  "</code>：<code>i</code> 跳过尾空格后停在 <code>'d'</code>，取出 <code>world</code>；再跳过中间空格，取出 <code>hello</code>；<code>words=['world','hello']</code> → <code>"world hello"</code>。</p>
<p class="thinking-step">5. 线性扫描每个字符最多常数次，列表里单词总长度仍为 O(n)；若面试要求原地，记「全局反转 + 区间内反转」模板，本题标准解以清晰双指针提取为主。</p>""",
        "code_steps": """<p class="code-step">1. <code>words = []</code>，<code>i = len(s) - 1</code></p>
<p class="code-step">2. 当 <code>i >= 0</code>：内层跳过空格使 <code>i</code> 指向某单词最右字符；若 <code>i &lt; 0</code> 则结束</p>
<p class="code-step">3. 令 <code>j = i</code>，向左直到 <code>j &lt; 0</code> 或 <code>s[j]==' '</code>，将 <code>s[j+1:i+1]</code> 加入 <code>words</code>，令 <code>i = j</code> 继续</p>
<p class="code-step">4. 返回 <code>' '.join(words)</code></p>
<p class="code-step">5. （等价一行式）<code>return ' '.join(s.split()[::-1])</code> — <code>split()</code> 无参会折叠任意空白</p>""",
        "code_python": """class Solution:
    def reverseWords(self, s: str) -> str:
        words: list[str] = []
        i = len(s) - 1
        while i >= 0:
            while i >= 0 and s[i] == ' ':
                i -= 1
            if i < 0:
                break
            j = i
            while j >= 0 and s[j] != ' ':
                j -= 1
            words.append(s[j + 1 : i + 1])
            i = j
        return ' '.join(words)""",
        "code_cpp": """class Solution {
public:
    string reverseWords(string s) {
        vector<string> words;
        int i = (int)s.size() - 1;
        while (i >= 0) {
            while (i >= 0 && s[i] == ' ') --i;
            if (i < 0) break;
            int j = i;
            while (j >= 0 && s[j] != ' ') --j;
            words.push_back(s.substr(j + 1, i - j));
            i = j;
        }
        string ans;
        for (int k = 0; k < (int)words.size(); ++k) {
            if (k) ans += ' ';
            ans += words[k];
        }
        return ans;
    }
};
// 时间 O(n)，空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 使用 <code>s.split(' ')</code>：连续空格会产生空字符串，<code>join</code> 后出现多余空格或空「单词」；应使用无参 <code>split()</code> 或双指针跳过任意长度空格。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 子串下标写错：左扩后单词是 <code>s[j+1:i+1]</code>（Python）或 <code>substr(j+1, i-j)</code>（C++ 长度 <code>i-j</code>），不要把 <code>j</code> 算进单词里。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 输出带首尾空格：应用 <code>join</code> 拼单词，而不是手工在结果两端或单词间反复加空格；从右扫描时也要先跳过<strong>尾部</strong>空格再取词。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：标准句</div>
    <code>"the sky is blue" → "blue is sky the"</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：首尾空格</div>
    <code>"  hello world  " → "world hello"</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：单词间多空格</div>
    <code>"a good   example" → "example good a"</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：单个单词</div>
    <code>"  word  " → "word"</code>（仅一词时逆序仍为自己）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：含数字的单词</div>
    <code>"s1 s2" → "s2 s1"</code>（题面允许字母与数字）
</div>""",
    },

    "maximum-product-subarray": {
        "type": "一维DP",
        "difficulty": "中等",
        "frontend_id": "152",
        "title": "乘积最大子数组",
        "time_complexity": "O(n)",
        "space_complexity": "O(1)",
        "description": """<p>给你一个整数数组 <code>nums</code>，请你找出数组中乘积最大的非空连续子数组（该子数组中至少包含一个数字），并返回该子数组所对应的乘积。</p>
<p>测试用例的答案是一个 <strong>32 位</strong> 整数。</p>
<p><strong>请注意</strong>，一个只包含一个元素的数组的乘积是这个元素的值。</p>
<p><code>1 ≤ nums.length ≤ 2×10⁴</code>，<code>-10 ≤ nums[i] ≤ 10</code>，任意子数组乘积均在 32 位有符号整数范围内。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [2,3,-2,4]</div>
    <div class="example-output">输出：6</div>
    <div class="example-explain">子数组 [2,3] 的乘积最大，为 6。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [-2,0,-1]</div>
    <div class="example-output">输出：0</div>
    <div class="example-explain">结果不能为 2：[-2,-1] 不是连续子数组（中间隔着 0）。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>cur_max</code></td><td>int</td><td><b>定义</b>：以当前下标 <code>i</code> <b>结尾</b> 的连续子数组的<strong>最大乘积</strong><br><b>维护</b>：与 #53 类似，每步要么从 <code>nums[i]</code> 重新开始，要么在「前一段最优结尾」上再乘 <code>nums[i]</code>；遇到负数时前一段的<strong>最小乘积</strong>乘负数可能翻身成最大<br><b>更新</b>：<code>cur_max = max(nums[i], cur_max * nums[i], cur_min * nums[i])</code>（三选一；也可先遇负交换 <code>cur_max</code> 与 <code>cur_min</code> 再递推）</td></tr>
    <tr><td><code>cur_min</code></td><td>int</td><td><b>定义</b>：以当前下标 <code>i</code> 结尾的连续子数组的<strong>最小乘积</strong><br><b>维护</b>：负数会翻转大小关系，必须保留「最负的结尾」供下一个负数翻成正的最大乘积<br><b>更新</b>：<code>cur_min = min(nums[i], cur_max * nums[i], cur_min * nums[i])</code>（与 <code>cur_max</code> 同步用<strong>上一轮</strong>值计算，或交换法等价实现）</td></tr>
    <tr><td><code>ans</code></td><td>int</td><td><b>定义</b>：遍历过程中见过的所有「以某位置结尾的子数组」中的全局最大乘积<br><b>维护</b>：每更新 <code>cur_max</code> 后 <code>ans = max(ans, cur_max)</code>；最优段可结束在任意位置<br><b>更新</b>：初值 <code>ans = nums[0]</code>（至少含一个元素），扫完返回 <code>ans</code></td></tr>
    <tr><td><code>i</code></td><td>int</td><td><b>定义</b>：从左到右扫描的下标，代表当前考察的子数组结尾<br><b>维护</b>：下标 0 用于初始化三个状态；<code>for i in range(1, n)</code> 递推<br><b>更新</b>：每轮读 <code>nums[i]</code>，刷新 <code>cur_max</code>、<code>cur_min</code>、<code>ans</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：枚举所有连续子区间 <code>[l..r]</code> 算乘积取最大，O(n²) 甚至逐项相乘 O(n³)，<code>n=2×10⁴</code> 必超时。</p>
<p class="thinking-step">2. 照搬 #53 最大子数组和：设 <code>dp[i]</code> = 以 <code>i</code> 结尾的最大乘积，写 <code>dp[i]=max(nums[i], dp[i-1]*nums[i])</code>？手推 <code>[2,3,-2,4]</code> 在 <code>-2</code> 处还算对，但 <code>[-2,3,-4]</code> 会得到 4 而非正确 24——因为前一个<strong>最小</strong>乘积 <code>-6</code> 乘 <code>-4</code> 才该变成最大。</p>
<p class="thinking-step">3. 关键观察：乘积里<strong>负负得正</strong>，状态不能只存「最大」，还要存「以当前结尾的最小乘积」<code>cur_min</code>；当前数为负时，「最大」应来自上一段最小乘积乘当前数。</p>
<p class="thinking-step">4. 手推 <code>[2,3,-2,4]</code>：<code>i=0</code> 三者均为 2；<code>i=1</code> 得 6；<code>i=2</code> 乘 -2 后 <code>cur_max=6*(-2)=-12</code> 或单独 -2，取 max 仍 6（子数组 [2,3]）；<code>i=3</code> <code>cur_max=max(4,-48,4)=4</code>，<code>ans</code> 保持 6。</p>
<p class="thinking-step">5. 遇见 <code>0</code>：乘积被「清零」，下一位置应从 <code>nums[i]</code> 重启——递推里 <code>max(nums[i], …)</code> 与 <code>min(nums[i], …)</code> 自然把 0 段切断；如 <code>[-2,0,-1]</code> 最大连续乘积为 0。</p>""",
        "code_steps": """<p class="code-step">1. 初始化 <code>cur_max = cur_min = ans = nums[0]</code></p>
<p class="code-step">2. 从下标 1 遍历到 <code>n-1</code>，记 <code>x = nums[i]</code></p>
<p class="code-step">3. 用<strong>旧</strong>的 <code>cur_max</code>、<code>cur_min</code> 计算临时乘积：同时考虑「接上前面」与「从 x 单起」</p>
<p class="code-step">4. 更新 <code>cur_max = max(x, cur_max*x, cur_min*x)</code>，<code>cur_min = min(x, cur_max*x, cur_min*x)</code>（注意用更新前的极值，或写法：若 <code>x&lt;0</code> 先 swap <code>cur_max,cur_min</code> 再 <code>cur_max=max(x,cur_max*x)</code>）</p>
<p class="code-step">5. <code>ans = max(ans, cur_max)</code>，返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def maxProduct(self, nums: list[int]) -> int:
        cur_max = cur_min = ans = nums[0]
        for i in range(1, len(nums)):
            x = nums[i]
            if x < 0:
                cur_max, cur_min = cur_min, cur_max
            cur_max = max(x, cur_max * x)
            cur_min = min(x, cur_min * x)
            ans = max(ans, cur_max)
        return ans""",
        "code_cpp": """class Solution {
public:
    int maxProduct(vector<int>& nums) {
        int cur_max = nums[0], cur_min = nums[0], ans = nums[0];
        for (int i = 1; i < (int)nums.size(); ++i) {
            int x = nums[i];
            if (x < 0) swap(cur_max, cur_min);
            cur_max = max(x, cur_max * x);
            cur_min = min(x, cur_min * x);
            ans = max(ans, cur_max);
        }
        return ans;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 只维护 <code>cur_max</code> 不用 <code>cur_min</code>：遇到连续偶数个负数会漏掉全局最大（如 <code>[-2,3,-4]</code> 应为 24）。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 同一轮递推里 <code>cur_max</code> 与 <code>cur_min</code> 互相覆盖：必须先用旧值算两个临时量，或采用「见负数先 swap 再递推」的等价写法。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 误以为答案一定是整个数组或 <code>cur_max</code> 在末尾：最优子数组可在中间结束（样例 [2,3]）；全程维护 <code>ans</code>。含 0 时不要强行跨过非连续元素。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：两个负数翻正</div>
    <code>nums = [-2, 3, -4] → 24</code>（子数组 [-2,3,-4]）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：含 0 切断</div>
    <code>nums = [-2, 0, -1] → 0</code>（不能跳过 0 连接 -2 与 -1）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：单元素</div>
    <code>nums = [-3] → -3</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：题面示例</div>
    <code>nums = [2, 3, -2, 4] → 6</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：全正数</div>
    <code>nums = [2, 3, 4] → 24</code>（整个数组即最优，与 #53 类同）
</div>""",
    },

    "find-minimum-in-rotated-sorted-array": {
        "type": "二分查找",
        "difficulty": "中等",
        "frontend_id": "153",
        "title": "寻找旋转排序数组中的最小值",
        "time_complexity": "O(log n)",
        "space_complexity": "O(1)",
        "description": """<p>已知一个长度为 <code>n</code> 的数组，预先按照升序排列，经由 <code>1</code> 到 <code>n</code> 次<strong>旋转</strong>后，得到输入数组。例如，原数组 <code>nums = [0,1,2,4,5,6,7]</code> 在变化后可能得到 <code>[4,5,6,7,0,1,2]</code>（旋转 4 次）或 <code>[0,1,2,4,5,6,7]</code>（旋转 7 次，等价于未旋转）。</p>
<p>给你一个元素值<strong>互不相同</strong>的数组 <code>nums</code>，它原来是一个升序排列的数组，并按上述情形进行了多次旋转。请你找出并返回数组中的<strong>最小元素</strong>。</p>
<p>你必须设计一个时间复杂度为 <code>O(log n)</code> 的算法解决此问题。</p>
<p><code>1 ≤ n ≤ 5000</code>，<code>-5000 ≤ nums[i] ≤ 5000</code>，<code>nums</code> 中所有整数互不相同。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [3,4,5,1,2]</div>
    <div class="example-output">输出：1</div>
    <div class="example-explain">原数组为 [1,2,3,4,5]，旋转 3 次得到输入数组。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [4,5,6,7,0,1,2]</div>
    <div class="example-output">输出：0</div>
    <div class="example-explain">原数组为 [0,1,2,4,5,6,7]，旋转 4 次得到输入数组。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：nums = [11,13,15,17]</div>
    <div class="example-output">输出：11</div>
    <div class="example-explain">原数组为 [11,13,15,17]，未发生有效旋转（或整圈旋转）。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>l, r</code></td><td>int</td><td><b>定义</b>：当前仍可能包含全局最小值的区间左右下标<br><b>维护</b>：最小值下标始终在 <code>[l, r]</code> 内；循环条件为 <code>l &lt; r</code>，结束时 <code>l == r</code> 指向答案<br><b>更新</b>：每轮用 <code>mid</code> 与中点右端 <code>nums[r]</code> 比较，排除不可能含最小值的一半</td></tr>
    <tr><td><code>mid</code></td><td>int</td><td><b>定义</b>：当前区间中点 <code>(l + r) // 2</code><br><b>维护</b>：将区间分为 <code>[l, mid]</code> 与 <code>[mid+1, r]</code>，用 <code>nums[mid]</code> 与 <code>nums[r]</code> 的大小关系判断「最小值」更靠左还是更靠右<br><b>更新</b>：每轮二分重新计算</td></tr>
    <tr><td><code>nums[mid] vs nums[r]</code></td><td>比较</td><td><b>定义</b>：若 <code>nums[mid] &lt; nums[r]</code>，说明 <code>r</code> 一侧仍保持原升序，最小值在左半含 <code>mid</code>；若 <code>nums[mid] &gt; nums[r]</code>，说明断点在中间右侧，最小值在 <code>[mid+1, r]</code><br><b>维护</b>：元素互不相同，不会出现 <code>nums[mid] == nums[r]</code> 需歧义处理（与 #154 II 不同）<br><b>更新</b>：前者 <code>r = mid</code>，后者 <code>l = mid + 1</code>（注意不能写 <code>r = mid - 1</code>，否则可能丢掉最小值）</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：线性扫描找最小值，O(n)——正确但与题面要求的 O(log n) 不符。</p>
<p class="thinking-step">2. 能不能像 #33 一样「先辨哪半有序」？可以，但本题只求<strong>数值</strong>不要下标，不必比较 <code>target</code>；更关键的是：比较 <code>nums[mid]</code> 与 <code>nums[r]</code> 就能判断最小值落在哪一侧——比「哪半升序」更直接。</p>
<p class="thinking-step">3. 直觉：<code>nums[r]</code> 是右端点。若 <code>nums[mid] &lt; nums[r]</code>，从 <code>mid</code> 到 <code>r</code> 仍呈升序，说明旋转「断点」不在 <code>(mid, r]</code> 内部，最小值在 <code>[l, mid]</code>；若 <code>nums[mid] &gt; nums[r]</code>，则 <code>mid</code> 仍处在断点左侧的大值区，最小值必在 <code>mid</code> 右侧。</p>
<p class="thinking-step">4. 手推 <code>[3,4,5,1,2]</code>：<code>l=0,r=4</code>，<code>mid=2, nums[mid]=5 &gt; nums[r]=2</code> → <code>l=3</code>；再 <code>mid=3, 1&lt;2</code> → <code>r=3</code>，退出循环 <code>l=r=3</code>，答案 <code>nums[3]=1</code>。</p>
<p class="thinking-step">5. 未旋转样例 <code>[11,13,15,17]</code>：始终满足 <code>nums[mid] &lt; nums[r]</code>，不断 <code>r=mid</code> 最终缩到左端，返回 11——与普通升序数组最小值一致。</p>""",
        "code_steps": """<p class="code-step">1. 初始化 <code>l = 0</code>，<code>r = len(nums) - 1</code></p>
<p class="code-step">2. 当 <code>l &lt; r</code>：取 <code>mid = (l + r) // 2</code></p>
<p class="code-step">3. 若 <code>nums[mid] &gt; nums[r]</code>：最小值在右半 → <code>l = mid + 1</code></p>
<p class="code-step">4. 否则（<code>nums[mid] &lt; nums[r]</code>）：最小值在左半含 <code>mid</code> → <code>r = mid</code></p>
<p class="code-step">5. 循环结束返回 <code>nums[l]</code>（此时 <code>l == r</code>）</p>""",
        "code_python": """class Solution:
    def findMin(self, nums: list[int]) -> int:
        l, r = 0, len(nums) - 1
        while l < r:
            mid = (l + r) // 2
            if nums[mid] > nums[r]:
                l = mid + 1
            else:
                r = mid
        return nums[l]""",
        "code_cpp": """class Solution {
public:
    int findMin(vector<int>& nums) {
        int l = 0, r = (int)nums.size() - 1;
        while (l < r) {
            int mid = l + (r - l) / 2;
            if (nums[mid] > nums[r])
                l = mid + 1;
            else
                r = mid;
        }
        return nums[l];
    }
};
// 时间 O(log n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> <code>nums[mid] &lt; nums[r]</code> 时应 <code>r = mid</code> 而非 <code>r = mid - 1</code>：最小值可能恰在 <code>mid</code>，错减会漏掉答案。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 循环写 <code>while l &lt;= r</code> 且用 <code>r = mid - 1</code> 的模板：本题应用 <code>while l &lt; r</code>，收缩到单点即答案，结构更干净。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 与 #33 混淆：#33 要判 <code>target</code> 落在哪段升序半区间；本题只比较 <code>mid</code> 与 <code>r</code>，不必显式维护「左半升序」分支。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单元素</div>
    <code>nums = [7] → 7</code>（<code>l=r=0</code>，循环不进入）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：未旋转升序</div>
    <code>nums = [11, 13, 15, 17] → 11</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：最小值在断点</div>
    <code>nums = [4, 5, 6, 7, 0, 1, 2] → 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：题面示例</div>
    <code>nums = [3, 4, 5, 1, 2] → 1</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：旋转 1 次</div>
    <code>nums = [2, 1] → 1</code>（首轮 <code>nums[0]&gt;nums[1]</code>，<code>l=1</code>）
</div>""",
    },

    "find-minimum-in-rotated-sorted-array-ii": {
        "type": "二分查找",
        "difficulty": "困难",
        "frontend_id": "154",
        "title": "寻找旋转排序数组中的最小值 II",
        "time_complexity": "O(log n) 均摊；最坏 O(n)（大量重复且 <code>nums[mid]==nums[r]</code> 时需线性收缩右端）",
        "space_complexity": "O(1)",
        "description": """<p>已知一个长度为 <code>n</code> 的数组，预先按照升序排列，经由 <code>1</code> 到 <code>n</code> 次<strong>旋转</strong>后，得到输入数组。例如，原数组 <code>nums = [0,1,4,4,5,6,7]</code> 在旋转 4 次后可能得到 <code>[4,5,6,7,0,1,4]</code>，旋转 7 次则回到 <code>[0,1,4,4,5,6,7]</code>。</p>
<p>给你一个可能存在<strong>重复元素</strong>的数组 <code>nums</code>，它原来是一个升序排列的数组，并按上述情形进行了多次旋转。请你找出并返回数组中的<strong>最小元素</strong>。</p>
<p>你必须尽可能减少整个过程的操作步骤。</p>
<p><code>1 &lt;= n &lt;= 5000</code>，<code>-5000 &lt;= nums[i] &lt;= 5000</code>。</p>
<p><strong>进阶：</strong>与 <a href="https://leetcode.cn/problems/find-minimum-in-rotated-sorted-array/">#153</a> 类似，但允许重复——相等时无法单凭 <code>mid</code> 与 <code>r</code> 判断最小值在哪一侧，算法复杂度会受影响。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [1,3,5]</div>
    <div class="example-output">输出：1</div>
    <div class="example-explain">无重复元素，与 #153 相同，最小值为 1。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [2,2,2,0,1]</div>
    <div class="example-output">输出：0</div>
    <div class="example-explain">存在多个 2；二分中会遇到 <code>nums[mid]==nums[r]</code>，需收缩右端才能逼近断点处的 0。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>l, r</code></td><td>int</td><td><b>定义</b>：当前仍可能包含全局最小值的区间左右下标<br><b>维护</b>：最小值始终在 <code>[l, r]</code> 内；循环条件 <code>l &lt; r</code>，结束时 <code>l == r</code> 处为候选答案<br><b>更新</b>：由 <code>mid</code> 与 <code>nums[r]</code> 三分比较决定缩左、缩右或仅 <code>r--</code></td></tr>
    <tr><td><code>mid</code></td><td>int</td><td><b>定义</b>：<code>(l + r) // 2</code><br><b>维护</b>：将区间分为 <code>[l, mid]</code> 与 <code>[mid+1, r]</code>，用 <code>nums[mid]</code> 与 <code>nums[r]</code> 判断最小值更靠左还是更靠右<br><b>更新</b>：每轮重算</td></tr>
    <tr><td><code>nums[mid] vs nums[r]</code></td><td>比较</td><td><b>定义</b>：<code>&gt;</code> 时最小值在右半 → <code>l = mid + 1</code>；<code>&lt;</code> 时最小值在左半含 <code>mid</code> → <code>r = mid</code>；<code>==</code> 时无法排除左或右（例如 <code>[2,2,2,0,1]</code> 中多个 2 挡住断点信息）<br><b>维护</b>：相等时 <strong>不能</strong> 随意选半边，但可确定 <code>nums[r]</code> 不是唯一最小值所在（或删去一个与 <code>mid</code> 等价的右端点不影响答案）<br><b>更新</b>：<code>nums[mid] == nums[r]</code> 时执行 <code>r -= 1</code>，缩小搜索范围且保持最小值仍在区间内</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：线性扫描 <code>min(nums)</code>，O(n)——正确，但题面要求尽可能少步骤，且与 #153 的二分思路一脉相承。</p>
<p class="thinking-step">2. 能否直接套用 #153？当元素互异时，<code>nums[mid]</code> 与 <code>nums[r]</code> 只有 &gt; 或 &lt;，逻辑完全相同；一旦出现重复，可能出现 <code>nums[mid] == nums[r]</code>，两种半边都「看起来」合法，硬选 <code>l=mid+1</code> 或 <code>r=mid</code> 都可能丢掉最小值。</p>
<p class="thinking-step">3. 相等时怎么办？观察：<code>nums[mid]==nums[r]</code> 说明右端点 <code>r</code> 与中间某处同值，若真最小值只在 <code>r</code>，则 <code>mid</code> 处也有同样小值；去掉 <code>r</code> 不会漏掉更小元素。因此安全操作是 <code>r -= 1</code>，牺牲一步 O(1) 换区间仍含答案。</p>
<p class="thinking-step">4. 手推 <code>[2,2,2,0,1]</code>：多轮可能遇 <code>mid</code> 与 <code>r</code> 均为 2，反复 <code>r--</code> 直至暴露出 <code>0,1</code>，再按 #153 规则落到 0。</p>
<p class="thinking-step">5. 复杂度直觉：无重复时与 #153 同为 O(log n)；若整段几乎全相同（如 <code>[1,1,1,1]</code>），会退化成接近 O(n) 次 <code>r--</code>——这正是「重复影响复杂度」的答案。</p>""",
        "code_steps": """<p class="code-step">1. <code>l = 0</code>，<code>r = len(nums) - 1</code></p>
<p class="code-step">2. 当 <code>l &lt; r</code>：取 <code>mid = (l + r) // 2</code></p>
<p class="code-step">3. 若 <code>nums[mid] &gt; nums[r]</code>：<code>l = mid + 1</code></p>
<p class="code-step">4. 若 <code>nums[mid] &lt; nums[r]</code>：<code>r = mid</code></p>
<p class="code-step">5. 否则（相等）：<code>r -= 1</code></p>
<p class="code-step">6. 返回 <code>nums[l]</code></p>""",
        "code_python": """class Solution:
    def findMin(self, nums: list[int]) -> int:
        l, r = 0, len(nums) - 1
        while l < r:
            mid = (l + r) // 2
            if nums[mid] > nums[r]:
                l = mid + 1
            elif nums[mid] < nums[r]:
                r = mid
            else:
                r -= 1
        return nums[l]""",
        "code_cpp": """class Solution {
public:
    int findMin(vector<int>& nums) {
        int l = 0, r = (int)nums.size() - 1;
        while (l < r) {
            int mid = l + (r - l) / 2;
            if (nums[mid] > nums[r])
                l = mid + 1;
            else if (nums[mid] < nums[r])
                r = mid;
            else
                --r;
        }
        return nums[l];
    }
};
// 均摊 O(log n)，最坏 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> <code>nums[mid] == nums[r]</code> 时仍用 #153 的 <code>r = mid</code> 或 <code>l = mid + 1</code>：可能排除含最小值的半边，WA。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 在相等分支写 <code>l++</code>：左端点也可能是重复大值，但无法保证最小值一定在右侧；标准写法是 <code>r--</code>，与多数题解一致且易证明不丢最小值。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忽略最坏复杂度：面试中应说明重复很多时可能退化 O(n)，并非严格 O(log n)。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单元素</div>
    <code>nums = [1] → 1</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：全相同</div>
    <code>nums = [1,1,1,1] → 1</code>（不断 <code>r--</code>，线性级收缩）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：无重复（等同 #153）</div>
    <code>nums = [1,3,5] → 1</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：题面示例 2</div>
    <code>nums = [2,2,2,0,1] → 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：重复掩盖断点</div>
    <code>nums = [3,3,1,3] → 1</code>（需正确处理 mid 与 r 相等的情形）
</div>""",
    },

    "min-stack": {
        "type": "设计题",
        "difficulty": "中等",
        "frontend_id": "155",
        "title": "最小栈",
        "time_complexity": "各项操作均摊 O(1)",
        "space_complexity": "O(n)（主栈与辅助栈各最多 n 个元素）",
        "description": """<p>设计一个支持 <code>push</code>、<code>pop</code>、<code>top</code> 操作，并能在<strong>常数时间</strong>内检索到最小元素的栈。</p>
<p>实现 <code>MinStack</code> 类：</p>
<ul>
<li><code>MinStack()</code> 初始化堆栈对象。</li>
<li><code>void push(int value)</code> 将元素 <code>value</code> 推入堆栈。</li>
<li><code>void pop()</code> 删除堆栈顶部的元素。</li>
<li><code>int top()</code> 获取堆栈顶部的元素。</li>
<li><code>int getMin()</code> 获取堆栈中的最小元素。</li>
</ul>
<p><code>-2<sup>31</sup> &lt;= val &lt;= 2<sup>31</sup> - 1</code>；<code>pop</code>、<code>top</code> 和 <code>getMin</code> 总是在<strong>非空栈</strong>上调用。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：["MinStack","push","push","push","getMin","pop","top","getMin"]<br>[[],[-2],[0],[-3],[],[],[],[]]</div>
    <div class="example-output">输出：[null,null,null,null,-3,null,0,-2]</div>
    <div class="example-explain"><code>push(-2)</code> 后最小值为 -2；再 <code>push(0)</code>、<code>push(-3)</code> 后 <code>getMin()</code> 为 -3；<code>pop</code> 弹出 -3 后 <code>top</code> 为 0，<code>getMin</code> 又回到 -2。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>stk</code></td><td>栈</td><td><b>定义</b>：按入栈顺序保存所有元素，栈顶为最近 <code>push</code> 的值<br><b>维护</b>：<code>top</code>/<code>pop</code> 只操作 <code>stk</code> 栈顶<br><b>更新</b>：<code>push</code> 压入 <code>val</code>；<code>pop</code> 弹出栈顶</td></tr>
    <tr><td><code>min_stk</code></td><td>栈（辅助）</td><td><b>定义</b>：与 <code>stk</code> 同步长度，栈顶为「当前 <code>stk</code> 中全体元素的最小值」<br><b>维护</b>：任意时刻 <code>min_stk.top() == min(stk)</code>（对当前栈内元素）<br><b>更新</b>：<code>push(v)</code> 时压入 <code>min(v, min_stk.top())</code>（空栈时压 <code>v</code>）；<code>pop</code> 时与 <code>stk</code> 同步弹出</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：<code>getMin</code> 时遍历整个栈找最小值，O(n)——<code>push</code>/<code>pop</code> 虽快，但题面要求「常数时间内检索最小元素」。</p>
<p class="thinking-step">2. 重复在哪里？每次 <code>push</code> 后，「当前最小值」只与<strong>新元素</strong>和<strong>旧最小值</strong>有关，不必每次 <code>getMin</code> 再扫一遍。</p>
<p class="thinking-step">3. 关键观察：若知道「去掉栈顶之前」的最小值，弹出栈顶后只需看上一层的记录。因此在每个栈层<strong>额外记住当时的全局最小值</strong>即可。</p>
<p class="thinking-step">4. 实现：主栈存数值，辅助栈存「压入该层后的最小值」；<code>getMin</code> 直接读辅助栈顶。也可单栈存 <code>(val, cur_min)</code> 二元组，语义相同。</p>
<p class="thinking-step">5. 重复最小值要压多份：例如连续 <code>push(0), push(0)</code>，辅助栈都应为 0，否则 <code>pop</code> 一次后丢失「最小仍是 0」的信息。</p>""",
        "code_steps": """<p class="code-step">1. 初始化空栈 <code>stk</code> 与 <code>min_stk</code></p>
<p class="code-step">2. <code>push(val)</code>：<code>stk.push(val)</code>；若 <code>min_stk</code> 空则 <code>min_stk.push(val)</code>，否则 <code>min_stk.push(min(val, min_stk.top()))</code></p>
<p class="code-step">3. <code>pop()</code>：同时弹出 <code>stk</code> 与 <code>min_stk</code> 栈顶</p>
<p class="code-step">4. <code>top()</code>：返回 <code>stk.top()</code></p>
<p class="code-step">5. <code>getMin()</code>：返回 <code>min_stk.top()</code></p>""",
        "code_python": """class MinStack:
    def __init__(self):
        self.stk: list[int] = []
        self.min_stk: list[int] = []

    def push(self, val: int) -> None:
        self.stk.append(val)
        if not self.min_stk:
            self.min_stk.append(val)
        else:
            self.min_stk.append(min(val, self.min_stk[-1]))

    def pop(self) -> None:
        self.stk.pop()
        self.min_stk.pop()

    def top(self) -> int:
        return self.stk[-1]

    def getMin(self) -> int:
        return self.min_stk[-1]""",
        "code_cpp": """class MinStack {
    vector<int> stk;
    vector<int> minStk;

public:
    MinStack() {}

    void push(int val) {
        stk.push_back(val);
        if (minStk.empty())
            minStk.push_back(val);
        else
            minStk.push_back(min(val, minStk.back()));
    }

    void pop() {
        stk.pop_back();
        minStk.pop_back();
    }

    int top() {
        return stk.back();
    }

    int getMin() {
        return minStk.back();
    }
};""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 辅助栈只在「出现更小值」时压入：连续相同最小值弹一层后 <code>getMin</code> 会错，应每层都同步压入当前最小值。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> <code>pop</code> 只弹主栈、不弹辅助栈：两栈长度错乱，后续 <code>getMin</code> 读到过期最小值。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 用全局变量 <code>cur_min</code> 且仅在变小才更新：<code>pop</code> 掉唯一最小元素后无法恢复次小，必须用栈记录历史。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：题面示例</div>
    <code>-2 → 0 → -3，getMin=-3；pop 后 top=0，getMin=-2</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单调递增</div>
    <code>push 1,2,3 → getMin 始终 1</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：重复最小值</div>
    <code>push 0,0,0 → getMin=0；连续 pop 两次后 getMin 仍为 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：INT 边界</div>
    <code>push -2^31 后 getMin 为该值；再 push 更大值不受影响</code>
</div>""",
    },

    "intersection-of-two-linked-lists": {
        "type": "链表指针",
        "difficulty": "简单",
        "frontend_id": "160",
        "title": "相交链表",
        "time_complexity": "O(m + n)（m、n 为两链长度）",
        "space_complexity": "O(1)（双指针换头写法；哈希表记录 A 的节点为 O(m)）",
        "description": """<p>给你两个单链表的头节点 <code>headA</code> 和 <code>headB</code>，请你找出并返回两个单链表相交的起始节点。如果两个链表不存在相交节点，返回 <code>null</code>。</p>
<p>图示两个链表在某一节点处开始共享后续节点（内存中<strong>同一节点对象</strong>）。题目数据保证整个链式结构中<strong>不存在环</strong>。</p>
<p><strong>注意：</strong>函数返回结果后，链表必须保持其原始结构。相交是「指针相同」，不是「节点值相同」。</p>
<p><code>1 &lt;= m, n &lt;= 3 × 10<sup>4</sup></code>，<code>1 &lt;= Node.val &lt;= 10<sup>5</sup></code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：intersectVal = 8, listA = [4,1,8,4,5], listB = [5,6,1,8,4,5], skipA = 2, skipB = 3</div>
    <div class="example-output">输出：Intersected at '8'</div>
    <div class="example-explain">从表头算起，A 相交前有 2 个节点，B 相交前有 3 个节点；值为 8 的节点是同一对象。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：intersectVal = 2, listA = [1,9,1,2,4], listB = [3,2,4], skipA = 3, skipB = 1</div>
    <div class="example-output">输出：Intersected at '2'</div>
    <div class="example-explain">相交节点值为 2；A 中与 B 中值为 1 的节点是不同对象，不能按值判相交。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：intersectVal = 0, listA = [2,6,4], listB = [1,5], skipA = 3, skipB = 2</div>
    <div class="example-output">输出：No intersection</div>
    <div class="example-explain">两链不相交，返回 <code>null</code>。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>pa</code></td><td>ListNode*</td><td><b>定义</b>：在链表 A 上行走的指针，走完 A 后从 <code>headB</code> 继续<br><b>维护</b>：与 <code>pb</code> 同步步进；每人走「本链全长 + 对方链前缀」后会在交点相遇（或同时变为 <code>null</code>）<br><b>更新</b>：若 <code>pa</code> 非空则 <code>pa = pa.next</code>，否则 <code>pa = headB</code></td></tr>
    <tr><td><code>pb</code></td><td>ListNode*</td><td><b>定义</b>：在链表 B 上行走的指针，走完 B 后从 <code>headA</code> 继续<br><b>维护</b>：与 <code>pa</code> 每轮各走一步，保证二者走过的总步数始终相等<br><b>更新</b>：若 <code>pb</code> 非空则 <code>pb = pb.next</code>，否则 <code>pb = headA</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：二重循环比对 A 中每个节点与 B 中每个节点是否「同一引用」，O(mn)——能过但偏慢。</p>
<p class="thinking-step">2. 哈希表：先把 A 的所有节点地址放进集合，再扫 B，第一个出现在集合里的节点即交点；时间 O(m+n)、空间 O(m)。</p>
<p class="thinking-step">3. 重复在哪里？相交后两链后缀完全相同，差的是相交前的「多出段」长度 |m−n|；若能先对齐起点再同步走，相遇处就是交点。</p>
<p class="thinking-step">4. 对齐写法：先数长度，长链多走 |m−n| 步，再双指针同步 <code>next</code>，直到相等或到尾。</p>
<p class="thinking-step">5. O(1) 空间的换头技巧：<code>pa</code> 走完 A 改从 <code>headB</code> 走，<code>pb</code> 走完 B 改从 <code>headA</code> 走；两人各走 m+n 步后必在交点相遇，不相交则同时到 <code>null</code>。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>headA</code> 或 <code>headB</code> 为空，直接返回 <code>null</code></p>
<p class="code-step">2. <code>pa = headA</code>，<code>pb = headB</code></p>
<p class="code-step">3. 当 <code>pa != pb</code> 时：各自前进一步（到尾则换到另一条链的头）</p>
<p class="code-step">4. 循环结束返回 <code>pa</code>（相交则为交点节点，否则二者皆为 <code>null</code>）</p>""",
        "code_python": """class Solution:
    def getIntersectionNode(self, headA: ListNode, headB: ListNode) -> Optional[ListNode]:
        if not headA or not headB:
            return None
        pa, pb = headA, headB
        while pa is not pb:
            pa = pa.next if pa else headB
            pb = pb.next if pb else headA
        return pa""",
        "code_cpp": """class Solution {
public:
    ListNode *getIntersectionNode(ListNode *headA, ListNode *headB) {
        if (!headA || !headB) return nullptr;
        ListNode* pa = headA;
        ListNode* pb = headB;
        while (pa != pb) {
            pa = pa ? pa->next : headB;
            pb = pb ? pb->next : headA;
        }
        return pa;
    }
};
// 时间 O(m+n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 按节点<strong>值</strong>相等判断相交：题目强调内存中同一对象；值相同的不同节点不是交点。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 比较时用 <code>pa.val == pb.val</code> 而非 <code>pa == pb</code>（引用相等）：会错选「碰巧同值」的节点。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 换头写法里写成死循环：循环条件必须是 <code>while (pa != pb)</code>，不相交时两者会同时变为 <code>null</code> 而退出。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：不相交</div>
    <code>listA = [2,6,4], listB = [1,5] → null</code>（官方示例 3）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：交点在中间</div>
    <code>官方示例 1：相交节点值 8</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：一条链是另一条的后缀</div>
    <code>A 较短，与 B 从 B 的某一节点起完全相同</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：同值不同节点</div>
    <code>示例 2 中两侧的 1 不是交点，交点为值为 2 的共享节点</code>
</div>""",
    },

    "find-peak-element": {
        "type": "二分查找",
        "difficulty": "中等",
        "frontend_id": "162",
        "title": "寻找峰值",
        "time_complexity": "O(log n)",
        "space_complexity": "O(1)",
        "description": """<p>峰值元素是指其值<strong>严格大于</strong>左右相邻值的元素。</p>
<p>给你一个整数数组 <code>nums</code>，找到峰值元素并返回其索引。数组可能包含多个峰值，返回<strong>任何一个峰值</strong>的位置即可。</p>
<p>你可以假设 <code>nums[-1] = nums[n] = -∞</code>（即两端视为负无穷）。</p>
<p>你必须实现时间复杂度为 <code>O(log n)</code> 的算法。</p>
<p><code>1 &lt;= nums.length &lt;= 1000</code>，<code>-2<sup>31</sup> &lt;= nums[i] &lt;= 2<sup>31</sup> - 1</code>，且对任意有效 <code>i</code> 有 <code>nums[i] != nums[i + 1]</code>（相邻不等，保证任意区间存在峰值）。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [1,2,3,1]</div>
    <div class="example-output">输出：2</div>
    <div class="example-explain">下标 2 的元素 3 严格大于左右邻居 2 与 1，是峰值。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [1,2,1,3,5,6,4]</div>
    <div class="example-output">输出：1 或 5</div>
    <div class="example-explain">索引 1（值 2）或索引 5（值 6）均可；函数返回其一即可。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>l, r</code></td><td>int</td><td><b>定义</b>：当前仍可能包含某一峰值的闭区间下标 <code>[l, r]</code><br><b>维护</b>：题目保证区间内总有峰值；循环条件 <code>l &lt; r</code>，结束时 <code>l == r</code> 即为所求峰值下标<br><b>更新</b>：每轮用 <code>mid</code> 与其右邻大小关系，丢弃不可能含峰的一半</td></tr>
    <tr><td><code>mid</code></td><td>int</td><td><b>定义</b>：当前区间中点 <code>(l + r) // 2</code><br><b>维护</b>：考察 <code>nums[mid]</code> 与 <code>nums[mid+1]</code> 的坡向：上坡说明峰值在右侧，下坡说明峰值在左侧（含 <code>mid</code>）<br><b>更新</b>：每轮二分重新计算</td></tr>
    <tr><td><code>nums[mid] vs nums[mid+1]</code></td><td>比较</td><td><b>定义</b>：相邻不等保证只有两种关系；<code>nums[mid] &lt; nums[mid+1]</code> 表示从 <code>mid</code> 往右在上升，峰值必在 <code>mid+1</code> 右侧<br><b>维护</b>：若 <code>nums[mid] &gt; nums[mid+1]</code>，则 <code>mid</code> 处已在下降段，峰值在 <code>[l, mid]</code><br><b>更新</b>：上坡 <code>l = mid + 1</code>；下坡 <code>r = mid</code>（不可写成 <code>r = mid - 1</code>，峰可能恰在 <code>mid</code>）</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：扫描每个下标 <code>i</code>（首尾用虚拟 <code>-∞</code>），检查是否严格大于两侧邻居，O(n)——正确但不满足 O(log n)。</p>
<p class="thinking-step">2. 能不能二分？关键不是「值有序」，而是<strong>坡向</strong>：<code>nums[i] &lt; nums[i+1]</code> 说明从 <code>i</code> 向右还在爬山，山上必有峰；反之说明峰在左边或就在 <code>i</code>。</p>
<p class="thinking-step">3. 重复在哪里？每轮只需看 <code>mid</code> 与 <code>mid+1</code> 一对相邻元素，就能排除一半下标——与 #852 山脉数组找峰顶同质，只是本题允许多峰且不必全局最大。</p>
<p class="thinking-step">4. 手推 <code>[1,2,3,1]</code>：<code>l=0,r=3</code>，<code>mid=1</code>，<code>2&lt;3</code> 上坡 → <code>l=2</code>；再 <code>mid=2</code>，<code>3&gt;1</code> 下坡 → <code>r=2</code>，退出得下标 2。</p>
<p class="thinking-step">5. 多峰示例 <code>[1,2,1,3,5,6,4]</code>：算法只追「当前半区间的坡向」，可能落在局部峰 2 或 6，均合法；边界虚拟 <code>-∞</code> 保证单元素与单调段也有峰。</p>""",
        "code_steps": """<p class="code-step">1. 若长度为 1，直接返回 0</p>
<p class="code-step">2. 初始化 <code>l = 0</code>，<code>r = len(nums) - 1</code></p>
<p class="code-step">3. 当 <code>l &lt; r</code>：取 <code>mid = (l + r) // 2</code></p>
<p class="code-step">4. 若 <code>nums[mid] &lt; nums[mid + 1]</code>：上坡，峰在右侧 → <code>l = mid + 1</code></p>
<p class="code-step">5. 否则：下坡或平顶不存在（相邻不等），峰在左侧含 <code>mid</code> → <code>r = mid</code></p>
<p class="code-step">6. 返回 <code>l</code>（此时 <code>l == r</code>）</p>""",
        "code_python": """class Solution:
    def findPeakElement(self, nums: list[int]) -> int:
        l, r = 0, len(nums) - 1
        while l < r:
            mid = (l + r) // 2
            if nums[mid] < nums[mid + 1]:
                l = mid + 1
            else:
                r = mid
        return l""",
        "code_cpp": """class Solution {
public:
    int findPeakElement(vector<int>& nums) {
        int l = 0, r = (int)nums.size() - 1;
        while (l < r) {
            int mid = l + (r - l) / 2;
            if (nums[mid] < nums[mid + 1])
                l = mid + 1;
            else
                r = mid;
        }
        return l;
    }
};
// 时间 O(log n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 下坡时写 <code>r = mid - 1</code>：峰值可能恰在 <code>mid</code>，错减会漏答或陷入错误区间。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 用 <code>nums[mid]</code> 与 <code>nums[mid-1]</code> 比较却照搬「上坡 l=mid+1」符号：方向与 <code>mid+1</code> 版本对调，容易写反分支。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 误以为必须找全局最大峰：题目允许任一局部峰；线性扫描找最大值虽能过部分数据，但不符合 O(log n) 要求。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单元素</div>
    <code>nums = [5] → 0</code>（虚拟两侧为 -∞）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：峰在开头（严格降序）</div>
    <code>nums = [3, 2, 1] → 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：峰在末尾（先升后收尾）</div>
    <code>nums = [1, 2, 3, 1] → 2</code>（官方示例 1）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：多峰任返其一</div>
    <code>nums = [1, 2, 1, 3, 5, 6, 4] → 1 或 5</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：相邻不等保证坡向明确</div>
    <code>nums = [1, 2] → 1</code>（上坡到底，尾峰）
</div>""",
    },

    "maximum-gap": {
        "type": "桶排序",
        "difficulty": "中等",
        "frontend_id": "164",
        "title": "最大间距",
        "time_complexity": "O(n)（两遍扫描建桶 + 桶间比较）",
        "space_complexity": "O(n)（n−1 个桶，每桶仅存 min/max）",
        "description": """<p>给定一个无序数组 <code>nums</code>，返回<strong>排序后相邻元素的最大差值</strong>。若元素个数小于 2，返回 <code>0</code>。</p>
<p>必须编写在<strong>线性时间</strong>内运行且使用<strong>线性额外空间</strong>的算法（不允许 O(n log n) 比较排序作为唯一手段）。</p>
<p><code>1 &lt;= nums.length &lt;= 10<sup>5</sup></code>，<code>0 &lt;= nums[i] &lt;= 10<sup>9</sup></code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [3,6,9,1]</div>
    <div class="example-output">输出：3</div>
    <div class="example-explain">排序后为 [1,3,6,9]，相邻最大差为 9−6 = 3（或 6−3 = 3）。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [10]</div>
    <div class="example-output">输出：0</div>
    <div class="example-explain">长度不足 2，无相邻对。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>lo, hi</code></td><td>int</td><td><b>定义</b>：数组全局最小值与最大值，排序后首尾元素<br><b>维护</b>：一遍线性扫描得到；若 <code>lo == hi</code> 则最大间距为 0<br><b>更新</b>：预处理一次，后续不再变</td></tr>
    <tr><td><code>bucket_size</code></td><td>int</td><td><b>定义</b>：<code>(hi - lo) / (n - 1)</code> 的整除值（<code>n = len(nums)</code>），将 <code>[lo, hi]</code> 均分成 <code>n−1</code> 段<br><b>维护</b>：抽屉原理：n 个数落在 n−1 个桶里，必有一桶空或多值同桶；<strong>最大间距必出现在相邻非空桶之间</strong>（桶内差不超过 <code>bucket_size</code>）<br><b>更新</b>：若 <code>bucket_size == 0</code>，值域过窄，直接返回 <code>hi - lo</code></td></tr>
    <tr><td><code>buckets[i].min / .max</code></td><td>pair</td><td><b>定义</b>：第 <code>i</code> 桶内所有落入该段的数的最小值与最大值；空桶记 <code>min=+∞</code>、<code>max=−∞</code><br><b>维护</b>：每个数只更新所在桶的 min/max，桶内不必排序<br><b>更新</b>：下标 <code>i = (num - lo) // bucket_size</code>；同桶多个数只收窄 min/max</td></tr>
    <tr><td><code>prev_max</code></td><td>int</td><td><b>定义</b>：按桶下标从小到大，上一个<strong>非空桶</strong>的 <code>max</code>；初始为 <code>lo</code>（全局最小在首桶）<br><b>维护</b>：跳过空桶；候选间距为当前非空桶的 <code>min − prev_max</code><br><b>更新</b>：处理完当前桶后 <code>prev_max = buckets[i].max</code></td></tr>
    <tr><td><code>ans</code></td><td>int</td><td><b>定义</b>：迄今为止见到的最大相邻间距（桶间意义下的下界）<br><b>维护</b>：每遇到一个非空桶，用 <code>bucket.min − prev_max</code> 尝试更新<br><b>更新</b>：<code>ans = max(ans, bucket.min − prev_max)</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：先排序再扫相邻差，O(n log n)——正确但违反「线性时间」约束。</p>
<p class="thinking-step">2. 能不能不排序？我们要的是<strong>排序后相邻</strong>的最大间隔；若把值域 <code>[lo, hi]</code> 切成 <code>n−1</code> 个等宽桶，每个桶宽 <code>bucket_size = (hi−lo)/(n−1)</code>，则同一桶内任意两数差 ≤ <code>bucket_size−1</code>，不可能贡献全局最大间距。</p>
<p class="thinking-step">3. 抽屉原理：n 个数放进 n−1 个桶，至少一个桶空。最大间距一定横跨某个空桶——等于「右侧非空桶最小值 − 左侧非空桶最大值」，只需记录每桶 min/max，按桶序比较。</p>
<p class="thinking-step">4. 手推 <code>[3,6,9,1]</code>：<code>lo=1, hi=9, n=4</code>，<code>bucket_size=8/3=2</code>。桶 0：[1,3]，桶 1：空，桶 2：[6,9]。间距：3−1=2（同桶忽略更优）、6−3=3、9−6=3 → 答案 3。</p>
<p class="thinking-step">5. 特例：<code>bucket_size==0</code> 时全体挤在窄区间，最大间距就是 <code>hi−lo</code>；长度 &lt; 2 直接返回 0。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>len(nums) &lt; 2</code>，返回 0</p>
<p class="code-step">2. 线性求 <code>lo、hi</code>；若 <code>lo == hi</code>，返回 0</p>
<p class="code-step">3. <code>n = len(nums)</code>，<code>bucket_size = (hi - lo) // (n - 1)</code>；若 <code>bucket_size == 0</code>，返回 <code>hi - lo</code></p>
<p class="code-step">4. 建 <code>n−1</code> 个桶，每桶 <code>(min=+∞, max=−∞)</code></p>
<p class="code-step">5. 对每个 <code>num</code>：<code>idx = (num - lo) // bucket_size</code>（注意 <code>hi</code> 落最后一桶），更新该桶 min/max</p>
<p class="code-step">6. <code>prev_max = lo</code>，<code>ans = 0</code>；从左到右扫桶，跳过空桶，否则 <code>ans = max(ans, bucket.min - prev_max)</code>，再 <code>prev_max = bucket.max</code></p>
<p class="code-step">7. 返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def maximumGap(self, nums: list[int]) -> int:
        n = len(nums)
        if n < 2:
            return 0
        lo, hi = min(nums), max(nums)
        if lo == hi:
            return 0
        bucket_size = (hi - lo) // (n - 1)
        if bucket_size == 0:
            return hi - lo
        bucket_count = n - 1
        buckets_min = [10**20] * bucket_count
        buckets_max = [-10**20] * bucket_count
        for num in nums:
            idx = (num - lo) // bucket_size
            if idx == bucket_count:
                idx = bucket_count - 1
            buckets_min[idx] = min(buckets_min[idx], num)
            buckets_max[idx] = max(buckets_max[idx], num)
        ans = 0
        prev_max = lo
        for i in range(bucket_count):
            if buckets_min[i] > buckets_max[i]:
                continue
            ans = max(ans, buckets_min[i] - prev_max)
            prev_max = buckets_max[i]
        return ans""",
        "code_cpp": """class Solution {
public:
    int maximumGap(vector<int>& nums) {
        int n = (int)nums.size();
        if (n < 2) return 0;
        int lo = nums[0], hi = nums[0];
        for (int x : nums) {
            lo = min(lo, x);
            hi = max(hi, x);
        }
        if (lo == hi) return 0;
        int bucketSize = (hi - lo) / (n - 1);
        if (bucketSize == 0) return hi - lo;
        int bucketCount = n - 1;
        vector<int> bMin(bucketCount, INT_MAX), bMax(bucketCount, INT_MIN);
        for (int num : nums) {
            int idx = (num - lo) / bucketSize;
            if (idx == bucketCount) idx = bucketCount - 1;
            bMin[idx] = min(bMin[idx], num);
            bMax[idx] = max(bMax[idx], num);
        }
        int ans = 0, prevMax = lo;
        for (int i = 0; i < bucketCount; ++i) {
            if (bMin[i] == INT_MAX) continue;
            ans = max(ans, bMin[i] - prevMax);
            prevMax = bMax[i];
        }
        return ans;
    }
};
// 时间 O(n)，空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 在桶内排序或比较桶内所有相邻差：浪费且仍可能漏掉跨桶最大间距；只需每桶 min/max。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> <code>hi</code> 映射桶下标越界：当 <code>(hi-lo)</code> 恰为 <code>bucket_size</code> 的整数倍时，<code>hi</code> 会算出下标 <code>n-1</code>，应压入最后一桶 <code>n-2</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记 <code>bucket_size==0</code> 分支：值域宽度小于 <code>n-1</code> 时整除为 0，不能再除，应直接返回 <code>hi-lo</code>。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：长度 1</div>
    <code>nums = [10] → 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：全相同</div>
    <code>nums = [5,5,5] → 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：官方示例</div>
    <code>nums = [3,6,9,1] → 3</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：两个元素</div>
    <code>nums = [1, 1000000000] → 999999999</code>（仅一对相邻）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：窄值域多元素</div>
    <code>nums = [1,2,3,4,5] → 1</code>（排序后相邻差均为 1）
</div>""",
    },

    "compare-version-numbers": {
        "type": "双指针",
        "difficulty": "中等",
        "frontend_id": "165",
        "title": "比较版本号",
        "time_complexity": "O(max(n, m))（n、m 为两串长度，每位修订号最多扫一遍）",
        "space_complexity": "O(1)（双指针原地解析；若 split 成数组则为 O(n+m)）",
        "description": """<p>给你两个<strong>版本号字符串</strong> <code>version1</code> 和 <code>version2</code>，请你比较它们。版本号由被点 <code>'.'</code> 分开的修订号组成。<strong>修订号的值</strong>是它<strong>转换为整数</strong>并忽略前导零。</p>
<p>比较版本号时，请按<strong>从左到右的顺序</strong>依次比较它们的修订号。如果其中一个版本字符串的修订号较少，则将缺失的修订号视为 <code>0</code>。</p>
<p>返回规则：若 <code>version1 &lt; version2</code> 返回 <code>-1</code>；若 <code>version1 &gt; version2</code> 返回 <code>1</code>；否则返回 <code>0</code>。</p>
<p><code>1 &lt;= version1.length, version2.length &lt;= 500</code>，仅含数字与 <code>'.'</code>，且均为有效版本号。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：version1 = "1.2", version2 = "1.10"</div>
    <div class="example-output">输出：-1</div>
    <div class="example-explain">第二段修订号：2 &lt; 10，故 version1 &lt; version2。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：version1 = "1.01", version2 = "1.001"</div>
    <div class="example-output">输出：0</div>
    <div class="example-explain">忽略前导零，"01" 与 "001" 均为整数 1。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：version1 = "1.0", version2 = "1.0.0.0"</div>
    <div class="example-output">输出：0</div>
    <div class="example-explain">修订号较少的一侧，缺失段按 0 比较。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>i, j</code></td><td>int</td><td><b>定义</b>：<code>version1</code>、<code>version2</code> 上当前要解析的<strong>下一段修订号</strong>的起始下标<br><b>维护</b>：每比完一对修订号后，分别跳到下一个 <code>'.'</code> 之后；若某串已扫完则对应指针停在串尾<br><b>更新</b>：读完一段数字后，若 <code>i &lt; n</code> 且当前为 <code>'.'</code> 则 <code>i++</code> 跳过点号（<code>j</code> 同理）</td></tr>
    <tr><td><code>v1, v2</code></td><td>int</td><td><b>定义</b>：本轮从两串各解析出的<strong>当前修订号</strong>（按题意转整数，前导零自然消失）<br><b>维护</b>：每轮外层循环开头置 0；在内层从 <code>i/j</code> 起连续读数字字符累加 <code>v = v*10 + digit</code>，遇 <code>'.'</code> 或串尾停止<br><b>更新</b>：若某串已无字符可读，该侧 <code>v</code> 保持 0（缺失修订号）</td></tr>
    <tr><td><code>n, m</code></td><td>int</td><td><b>定义</b>：两版本串长度<br><b>维护</b>：循环条件 <code>i &lt; n or j &lt; m</code>：任一侧还有未比较的修订段就继续<br><b>更新</b>：初始化后不变</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力思路：把两串按 <code>'.'</code> 切成数组，逐段转成整数比较；较短的一侧后面补 0。正确，但会多占 O(n+m) 空间。</p>
<p class="thinking-step">2. 重复在哪里？每一「段」的比较规则相同：读数字 → 比大小 → 不等则返回答案。不必真的 split，只需知道下一段从哪开始。</p>
<p class="thinking-step">3. 用双指针 <code>i、j</code> 分别停在两串当前段起点；每轮把连续数字解析成 <code>v1、v2</code>（前导零在累加时自动等价于整数比较），比完再跳过点号。</p>
<p class="thinking-step">4. 坑在「字符串比较」：不能用 <code>"2" &gt; "10"</code> 的字典序；必须按整数比，故示例 <code>1.2</code> 与 <code>1.10</code> 得 -1。</p>
<p class="thinking-step">5. 当一侧已结束、另一侧还有段时，已结束侧本轮 <code>v=0</code>，等价于官方「缺失修订号视为 0」。</p>""",
        "code_steps": """<p class="code-step">1. <code>n, m = len(version1), len(version2)</code>，<code>i = j = 0</code></p>
<p class="code-step">2. 当 <code>i &lt; n or j &lt; m</code>：本轮 <code>v1 = v2 = 0</code></p>
<p class="code-step">3. 从 <code>i</code> 起读 <code>version1</code> 的数字直到 <code>'.'</code> 或结尾，累加得 <code>v1</code>，指针移到段末；若还有 <code>'.'</code> 则 <code>i++</code> 跳过</p>
<p class="code-step">4. 对 <code>version2</code> 与 <code>j</code> 做同样操作得 <code>v2</code></p>
<p class="code-step">5. 若 <code>v1 &gt; v2</code> 返回 <code>1</code>，若 <code>v1 &lt; v2</code> 返回 <code>-1</code>；否则继续下一轮</p>
<p class="code-step">6. 所有段均相等，返回 <code>0</code></p>""",
        "code_python": """class Solution:
    def compareVersion(self, version1: str, version2: str) -> int:
        n, m = len(version1), len(version2)
        i = j = 0
        while i < n or j < m:
            v1 = v2 = 0
            while i < n and version1[i] != '.':
                v1 = v1 * 10 + int(version1[i])
                i += 1
            while j < m and version2[j] != '.':
                v2 = v2 * 10 + int(version2[j])
                j += 1
            if i < n:
                i += 1  # 跳过 '.'
            if j < m:
                j += 1
            if v1 > v2:
                return 1
            if v1 < v2:
                return -1
        return 0""",
        "code_cpp": """class Solution {
public:
    int compareVersion(string version1, string version2) {
        int n = version1.size(), m = version2.size();
        int i = 0, j = 0;
        while (i < n || j < m) {
            int v1 = 0, v2 = 0;
            while (i < n && version1[i] != '.') {
                v1 = v1 * 10 + (version1[i] - '0');
                i++;
            }
            while (j < m && version2[j] != '.') {
                v2 = v2 * 10 + (version2[j] - '0');
                j++;
            }
            if (i < n) i++;
            if (j < m) j++;
            if (v1 > v2) return 1;
            if (v1 < v2) return -1;
        }
        return 0;
    }
};
// 时间 O(max(n,m))，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 直接按字符串字典序比较每一段：<code>"2" &gt; "10"</code> 为真，但整数 2 &lt; 10，必须 parse 成 int 再比。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记较短版本缺失段等价于 0：<code>1.0</code> 与 <code>1.0.0</code> 应返回 0，循环要在「任一侧还有未读段或当前段」意义下继续直到双指针都越界。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 解析完数字后无条件 <code>i++</code>：串尾没有 <code>'.'</code> 时不要多跳，应仅在 <code>i &lt; n</code>（且刚读完一段）时跳过点号。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：前导零</div>
    <code>version1 = "1.01", version2 = "1.001" → 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：段数不同</div>
    <code>version1 = "1.0", version2 = "1.0.0.0" → 0</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：数值差在较长段</div>
    <code>version1 = "1.2", version2 = "1.10" → -1</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：单段版本</div>
    <code>version1 = "2", version2 = "2.0.0" → 0</code>
</div>""",
    },

    "fraction-to-recurring-decimal": {
        "type": "数学模拟",
        "difficulty": "中等",
        "frontend_id": "166",
        "title": "分数到小数",
        "time_complexity": "O(k)（k 为输出小数位数，题目保证答案长度 &lt; 10⁴）",
        "space_complexity": "O(k)（哈希表记录出现过的余数及在答案中的下标）",
        "description": """<p>给定两个整数，分别表示分数的分子 <code>numerator</code> 和分母 <code>denominator</code>，以<strong>字符串形式返回小数</strong>。</p>
<p>如果小数部分为循环小数，则将循环的部分括在括号内。若存在多个答案，返回任意一个即可。对于所有给定输入，保证答案字符串长度小于 <code>10<sup>4</sup></code>。</p>
<p><strong>注意：</strong>若分数可表示为有限小数，则<strong>必须</strong>返回有限形式（不能多写无意义的循环括号）。</p>
<p><code>-2<sup>31</sup> &lt;= numerator, denominator &lt;= 2<sup>31</sup> - 1</code>，<code>denominator != 0</code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：numerator = 1, denominator = 2</div>
    <div class="example-output">输出："0.5"</div>
    <div class="example-explain">1 ÷ 2 = 0.5，有限小数，无需括号。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：numerator = 2, denominator = 1</div>
    <div class="example-output">输出："2"</div>
    <div class="example-explain">整除，无小数点。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：numerator = 4, denominator = 333</div>
    <div class="example-output">输出："0.(012)"</div>
    <div class="example-explain">竖式除法余数开始重复，循环节为 012。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>a, b</code></td><td>long / int</td><td><b>定义</b>：分子、分母的<strong>绝对值</strong>，用于竖式除法（符号单独处理）<br><b>维护</b>：初始化后只参与整除与取余，符号由 <code>neg = (分子&lt;0) XOR (分母&lt;0)</code> 决定<br><b>更新</b>：<code>a = abs(numerator)</code>，<code>b = abs(denominator)</code> 一次完成</td></tr>
    <tr><td><code>rem</code></td><td>int</td><td><b>定义</b>：当前竖式一步后的<strong>余数</strong>（下一阶段被除数）<br><b>维护</b>：整数部分算完后 <code>rem = a % b</code>；小数每位：<code>rem = (rem*10) % b</code><br><b>更新</b>：若 <code>rem == 0</code> 则有限小数，结束；若 <code>rem</code> 曾在表中出现过则进入循环节</td></tr>
    <tr><td><code>idx</code></td><td>map[int,int]</td><td><b>定义</b>：<strong>余数 → 该余数首次出现时答案串的下标</strong>（用于插入 <code>'('</code>）<br><b>维护</b>：每在余数非零且未见过时，<code>idx[rem] = len(ans)</code>（紧接即将写入的一位之前）<br><b>更新</b>：再次见到同一 <code>rem</code> 时，在 <code>idx[rem]</code> 处插入 <code>'('</code> 并追加 <code>')'</code></td></tr>
    <tr><td><code>ans</code></td><td>list[str] / string</td><td><b>定义</b>：正在构造的结果字符串（含可选负号、整数部分、<code>'.'</code> 与小数位）<br><b>维护</b>：先写符号与 <code>str(a//b)</code>；有余数则写 <code>'.'</code> 再循环乘 10 取商<br><b>更新</b>：每位商 <code>rem*10//b</code> 追加到 <code>ans</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：用 Python <code>decimal</code> 或高精度一直除下去再肉眼找循环——不可控且违背「模拟竖式」考点。</p>
<p class="thinking-step">2. 小学竖式：先整数商，余数乘 10 再除，得到的商即下一位小数；余数为 0 则停（有限小数）。</p>
<p class="thinking-step">3. 重复在哪里？<strong>余数一旦重复，后续商序列必然重复</strong>（因为下一步只由当前余数唯一决定）。所以用哈希表记录「余数第一次出现时在答案里的位置」即可标出循环节起点。</p>
<p class="thinking-step">4. 符号与边界：结果正负看分子分母异号；<code>numerator=0</code> 直接 <code>"0"</code>；不能对整除结果多写 <code>".0"</code>（示例 2/1 → <code>"2"</code>）。</p>
<p class="thinking-step">5. 实现注意 <code>INT_MIN</code> 取绝对值溢出：先转 <code>long long</code>（C++）或 Python 自带大整数再取 abs。</p>""",
        "code_steps": """<p class="code-step">1. 若 <code>numerator == 0</code> 返回 <code>"0"</code></p>
<p class="code-step">2. <code>neg = (numerator &lt; 0) ^ (denominator &lt; 0)</code>，<code>a, b = abs(分子), abs(分母)</code></p>
<p class="code-step">3. 构造答案：若 <code>neg</code> 加 <code>'-'</code>，追加整数部分 <code>a // b</code></p>
<p class="code-step">4. <code>rem = a % b</code>；若 <code>rem == 0</code> 返回（无小数点）</p>
<p class="code-step">5. 追加 <code>'.'</code>，<code>idx = {}</code>；当 <code>rem != 0</code>：若 <code>rem in idx</code> 则插入 <code>'('</code> 并加 <code>')'</code> 后 break</p>
<p class="code-step">6. 否则 <code>idx[rem] = len(ans)</code>，<code>rem *= 10</code>，追加 <code>str(rem // b)</code>，<code>rem %= b</code></p>
<p class="code-step">7. 拼接并返回字符串</p>""",
        "code_python": """class Solution:
    def fractionToDecimal(self, numerator: int, denominator: int) -> str:
        if numerator == 0:
            return "0"
        neg = (numerator < 0) ^ (denominator < 0)
        a, b = abs(numerator), abs(denominator)
        ans = ["-"] if neg else []
        ans.append(str(a // b))
        rem = a % b
        if rem == 0:
            return "".join(ans)
        ans.append(".")
        idx = {}  # 余数 -> 循环左括号应插入的下标
        while rem:
            if rem in idx:
                ans.insert(idx[rem], "(")
                ans.append(")")
                break
            idx[rem] = len(ans)
            rem *= 10
            ans.append(str(rem // b))
            rem %= b
        return "".join(ans)""",
        "code_cpp": """class Solution {
public:
    string fractionToDecimal(int numerator, int denominator) {
        if (numerator == 0) return "0";
        using ll = long long;
        bool neg = (numerator < 0) ^ (denominator < 0);
        ll a = llabs((ll)numerator), b = llabs((ll)denominator);
        string ans;
        if (neg) ans.push_back('-');
        ans += to_string(a / b);
        ll rem = a % b;
        if (rem == 0) return ans;
        ans.push_back('.');
        unordered_map<ll, int> idx;
        while (rem) {
            if (idx.count(rem)) {
                ans.insert(idx[rem], "(");
                ans.push_back(')');
                break;
            }
            idx[rem] = ans.size();
            rem *= 10;
            ans.push_back('0' + rem / b);
            rem %= b;
        }
        return ans;
    }
};
// 时间 O(k)，空间 O(k)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记在<strong>写入下一位商之前</strong>记录 <code>idx[rem]</code>：括号应标在「该余数第一次将要产出的那位」之前，顺序错会导致 <code>0.(012)</code> 变成错误分界。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 整除时仍输出 <code>".0"</code>：余数为 0 应直接返回整数串，不要加点。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> <code>numerator = INT_MIN</code> 时 C++ 中 <code>abs(numerator)</code> 仍溢出，必须先转成 <code>long long</code> 再 <code>llabs</code>。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：分子为 0</div>
    <code>numerator = 0, denominator = 3 → "0"</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：整除</div>
    <code>numerator = 2, denominator = 1 → "2"</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：结果为负</div>
    <code>numerator = -1, denominator = 2 → "-0.5"</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：循环小数</div>
    <code>numerator = 1, denominator = 3 → "0.(3)"</code>
</div>""",
    },

    "excel-sheet-column-title": {
        "type": "数学模拟",
        "difficulty": "简单",
        "frontend_id": "168",
        "title": "Excel 表列名称",
        "time_complexity": "O(log₂₆ n)（每次将 n 缩减约 26 倍，等价于结果字符串长度）",
        "space_complexity": "O(log₂₆ n)（存放结果字符，或原地拼接到字符串前）",
        "description": """<p>给你一个整数 <code>columnNumber</code>，返回它在 Excel 表中相对应的列名称。</p>
<p>例如：<code>A → 1</code>，<code>B → 2</code>，…，<code>Z → 26</code>，<code>AA → 27</code>，<code>AB → 28</code>，…</p>
<p><code>1 &lt;= columnNumber &lt;= 2<sup>31</sup> - 1</code></p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：columnNumber = 1</div>
    <div class="example-output">输出："A"</div>
    <div class="example-explain">最小列号对应单字母 A。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：columnNumber = 28</div>
    <div class="example-output">输出："AB"</div>
    <div class="example-explain">27 为 AA，28 为 AB。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：columnNumber = 701</div>
    <div class="example-output">输出："ZY"</div>
    <div class="example-explain">26×26 + 25 = 701，最高位 Z、次位 Y。</div>
</div>
<div class="example-block">
    <h4>示例 4</h4>
    <div class="example-input">输入：columnNumber = 2147483647</div>
    <div class="example-output">输出："FXSHRXW"</div>
    <div class="example-explain">接近 int 上界的列名，验证无溢出且长度正确。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>n</code></td><td>int</td><td><b>定义</b>：输入列号 <code>columnNumber</code>，在循环中逐层「剥掉」最低位字母对应的 1~26 权值<br><b>维护</b>：只要 <code>n &gt; 0</code> 就继续生成一位；循环结束时 <code>n</code> 应为 0<br><b>更新</b>：每轮先 <code>n -= 1</code>（把 1 起始映射对齐到 0 起始），再 <code>n //= 26</code></td></tr>
    <tr><td><code>rem</code></td><td>int</td><td><b>定义</b>：<code>n -= 1</code> 之后，当前最低「数位」在 0~25 之间，对应字母 <code>A + rem</code><br><b>维护</b>：仅在每轮循环内使用，不写回状态<br><b>更新</b>：<code>rem = n % 26</code>，紧接着输出 <code>chr(ord('A') + rem)</code></td></tr>
    <tr><td><code>ans</code></td><td>list[str] / string</td><td><b>定义</b>：从低到高收集到的字母序列（最后需反转才是 MSB→LSB 的列名）<br><b>维护</b>：每轮在尾部（或头部）追加一位字母<br><b>更新</b>：推荐 <code>ans.append(字母)</code> 后 <code>return ''.join(ans[::-1])</code>，或 <code>ans = 字母 + ans</code> 前置拼接</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：从 1 开始模拟 Excel 列名递增（A,B,…,Z,AA,…），数到 <code>columnNumber</code> 为止——每步可能要进位多位，最坏 O(n)，<code>n≈2×10⁹</code> 不可接受。</p>
<p class="thinking-step">2. 像 26 进制？试 <code>28</code>：若直接 <code>28 % 26 = 2 → C</code>、<code>28//26 = 1 → A</code> 会得到 <code>AC</code>，正确答案却是 <code>AB</code>。说明这不是普通的 0 起始进制。</p>
<p class="thinking-step">3. 差异在哪：<strong>Excel 没有「0」这一位</strong>，只有 1~26 对应 A~Z；<code>26</code> 是 <code>Z</code> 而不是 <code>AZ</code> 或 <code>1Z</code>。等价于每位的权是 26 的幂，但数字从 1 计数——可看成「每次取最低位前先整体减 1」，把 1~26 平移到 0~25 再 mod 26。</p>
<p class="thinking-step">4. 手推 <code>n=26</code>：减 1 得 25，<code>25%26=25→Z</code>，<code>n=0</code> 结束，结果 <code>Z</code>（不是 <code>AZ</code>）。<code>n=27</code>：25→Z 后 <code>n=1</code>；再减 1 得 0，<code>0%26=0→A</code>，反转得 <code>AZ</code>… 等等 27 应为 AA。再推：27 减 1=26，26%26=0→A，n=1；1减1=0，0%26=0→A，ans=[A,A]→AA ✓。</p>
<p class="thinking-step">5. 统一写法：<code>while n: n -= 1; ans += chr(n%26+'A'); n //= 26</code>，最后反转字符串即可。</p>""",
        "code_steps": """<p class="code-step">1. 初始化空结果 <code>ans</code>（列表或字符串），<code>n = columnNumber</code></p>
<p class="code-step">2. <code>while n &gt; 0</code>：<code>n -= 1</code></p>
<p class="code-step">3. 追加当前最低位字母：<code>chr(ord('A') + n % 26)</code>（Python 可用 <code>chr(n % 26 + ord('A'))</code>）</p>
<p class="code-step">4. <code>n //= 26</code>，回到步骤 2</p>
<p class="code-step">5. 将 <code>ans</code> 反转后拼接返回（若采用头插法则无需反转）</p>""",
        "code_python": """class Solution:
    def convertToTitle(self, columnNumber: int) -> str:
        ans = []
        n = columnNumber
        while n:
            n -= 1
            ans.append(chr(ord("A") + n % 26))
            n //= 26
        return "".join(ans[::-1])""",
        "code_cpp": """class Solution {
public:
    string convertToTitle(int columnNumber) {
        string ans;
        long long n = columnNumber;
        while (n > 0) {
            n -= 1;
            ans.push_back('A' + n % 26);
            n /= 26;
        }
        reverse(ans.begin(), ans.end());
        return ans;
    }
};
// 时间 O(log n)，空间 O(log n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 直接当 26 进制、<strong>不做 <code>n -= 1</code></strong>：会把 26 编成 <code>AZ</code>、28 编成 <code>AC</code> 等，与 Excel 规则不符。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 字母顺序反了：低位先算出来，若忘记 <code>reverse</code>（或头插），会得到左右颠倒的列名。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 用 <code>n % 26 == 0</code> 特判补 <code>Z</code> 的写法容易写乱进位；统一「先减一再取模」更不容易错。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：最小输入</div>
    <code>columnNumber = 1 → "A"</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单字母边界 Z</div>
    <code>columnNumber = 26 → "Z"</code>（不是 AZ）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：进位到双字母</div>
    <code>columnNumber = 27 → "AA"</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：大整数</div>
    <code>columnNumber = 2147483647 → "FXSHRXW"</code>（官方示例 4）
</div>""",
    },

    "excel-sheet-column-number": {
        "type": "数学模拟",
        "difficulty": "简单",
        "frontend_id": "171",
        "title": "Excel 表列序号",
        "time_complexity": "O(m)（m 为列名字符串长度，每位常数时间递推）",
        "space_complexity": "O(1)（除输入外只维护一个累加标量）",
        "description": """<p>给你一个字符串 <code>columnTitle</code>，表示 Excel 表格中的列名称。返回<strong>该列名称对应的列序号</strong>。</p>
<p>例如：<code>A → 1</code>，<code>B → 2</code>，…，<code>Z → 26</code>，<code>AA → 27</code>，<code>AB → 28</code>，…</p>
<p><code>1 &lt;= columnTitle.length &lt;= 7</code>，列名仅由大写英文字母组成。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：columnTitle = "A"</div>
    <div class="example-output">输出：1</div>
    <div class="example-explain">最短列名，单字母 A 对应序号 1。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：columnTitle = "AB"</div>
    <div class="example-output">输出：28</div>
    <div class="example-explain">A 为第 1 位、B 为第 26 位：1×26 + 2 = 28。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：columnTitle = "ZY"</div>
    <div class="example-output">输出：701</div>
    <div class="example-explain">Z→26，Y→25：26×26 + 25 = 701。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>ans</code></td><td>int</td><td><b>定义</b>：当前已读前缀所代表的 Excel 列序号，初值 0<br><b>维护</b>：从左到右每读入一位字母后，<code>ans</code> 表示「前缀列名」的数值<br><b>更新</b>：见 <code>d</code> 一行，<code>ans = ans * 26 + d</code>（霍纳法则 / 进制累加）</td></tr>
    <tr><td><code>d</code></td><td>int</td><td><b>定义</b>：当前字符在 Excel 字母表中的「数位值」，<code>A→1</code>，…，<code>Z→26</code>（注意不是 0 起始）<br><b>维护</b>：每轮仅由当前字符 <code>c</code> 计算得到，不写回循环外状态<br><b>更新</b>：<code>d = ord(c) - ord('A') + 1</code>（大写 A~Z）</td></tr>
    <tr><td><code>c</code></td><td>char</td><td><b>定义</b>：<code>columnTitle</code> 从左到右的当前位字母<br><b>维护</b>：for 循环迭代变量，保证从左（高位）到右（低位）处理<br><b>更新</b>：每轮取下一个字符，对应 Excel 列名的高位到低位</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：从列号 1 开始按 Excel 规则自增列名（A,B,…,Z,AA,…），直到字符串等于 <code>columnTitle</code> 再返回序号——列号可能很大，不可接受。</p>
<p class="thinking-step">2. 与 #168「数→名」互为逆运算：那边是「先减一再 mod 26」从低位剥字母；这边应从左到右把每一位并进总数。</p>
<p class="thinking-step">3. 试 <code>"AB"</code>：若把字母当 0 起始（A=0,B=1），得 0×26+1=1 再… 会错。Excel 没有 0，<strong>A=1, B=2, …, Z=26</strong>。</p>
<p class="thinking-step">4. 看成 26 进制但数位范围 1~26：已读前缀 <code>P</code>，再接字母 <code>c</code> 相当于 <code>P × 26 + value(c)</code>。例：<code>""</code>→读 A：<code>0×26+1=1</code>；再读 B：<code>1×26+2=28</code> ✓。</p>
<p class="thinking-step">5. 验证 <code>"ZY"</code>：Z 得 26；再 Y：<code>26×26+25=701</code> ✓。一趟扫描即可。</p>""",
        "code_steps": """<p class="code-step">1. <code>ans = 0</code></p>
<p class="code-step">2. 从左到右遍历 <code>columnTitle</code> 每个字符 <code>c</code></p>
<p class="code-step">3. <code>d = ord(c) - ord('A') + 1</code></p>
<p class="code-step">4. <code>ans = ans * 26 + d</code></p>
<p class="code-step">5. 遍历结束返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def titleToNumber(self, columnTitle: str) -> int:
        ans = 0
        for c in columnTitle:
            ans = ans * 26 + (ord(c) - ord("A") + 1)
        return ans""",
        "code_cpp": """class Solution {
public:
    int titleToNumber(string columnTitle) {
        long long ans = 0;
        for (char c : columnTitle) {
            ans = ans * 26 + (c - 'A' + 1);
        }
        return (int)ans;
    }
};
// 时间 O(m)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 把 <code>A</code> 当成 0：<code>ans * 26 + (c-'A')</code> 会让 <code>"A"→0</code>、<code>"B"→1</code>，整体少 1。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 从右往左算却忘记与 #168 配套的「减一」规则，容易和数→名的逻辑混用写错。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> C++ 中 <code>ans</code> 用 <code>int</code> 累乘：本题 <code>m≤7</code> 最大约 <code>8×10⁹</code>，仍建议用 <code>long long</code> 中间计算更稳妥。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单字母最小</div>
    <code>columnTitle = "A" → 1</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：单字母 Z</div>
    <code>columnTitle = "Z" → 26</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：双字母进位</div>
    <code>columnTitle = "AA" → 27</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：较长列名上界</div>
    <code>columnTitle = "FXSHRXW" → 2147483647</code>（与 #168 示例 4 互逆）
</div>""",
    },

    "factorial-trailing-zeroes": {
        "type": "数学模拟",
        "difficulty": "中等",
        "frontend_id": "172",
        "title": "阶乘后的零",
        "time_complexity": "O(log₅ n)（每次把 n 除以 5，循环次数约为 log₅ n）",
        "space_complexity": "O(1)（除输入外只维护累加标量）",
        "description": """<p>给定一个整数 <code>n</code>，返回 <code>n!</code> 结果中<strong>尾随零</strong>的数量。</p>
<p>提示：<code>n! = n × (n - 1) × (n - 2) × … × 3 × 2 × 1</code>。</p>
<p><code>0 ≤ n ≤ 10<sup>4</sup></code></p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：n = 3</div>
    <div class="example-output">输出：0</div>
    <div class="example-explain">3! = 6，末尾没有 0。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：n = 5</div>
    <div class="example-output">输出：1</div>
    <div class="example-explain">5! = 120，末尾有 1 个 0。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：n = 0</div>
    <div class="example-output">输出：0</div>
    <div class="example-explain">约定 0! = 1，不含尾随零。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>ans</code></td><td>int</td><td><b>定义</b>：<code>n!</code> 末尾 0 的个数，初值 0<br><b>维护</b>：每累加一批「含因子 5 的乘数」贡献，<code>ans</code> 单调不减<br><b>更新</b>：每轮 <code>ans += n // 5</code>（见 <code>n</code> 的更新后含义：当前阶乘段内 5 的幂次计数）</td></tr>
    <tr><td><code>n</code></td><td>int</td><td><b>定义</b>：循环中每次除以 5 后的商，表示「按 5 的幂次分层统计」时的有效上界<br><b>维护</b>：初值为题目输入；<code>n &gt; 0</code> 时继续统计更高阶的 25、125… 带来的额外因子 5<br><b>更新</b>：<code>n = n // 5</code>；下一轮 <code>n // 5</code> 等价于累加 <code>⌊n/25⌋</code>、<code>⌊n/125⌋</code> …</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：真的算 <code>n!</code> 再数末尾有几个 0——<code>n</code> 可到 10<sup>4</sup>，阶乘远超 64 位整数，不可行。</p>
<p class="thinking-step">2. 尾随零来自乘积中的因子 10；而 <code>10 = 2 × 5</code>。在 <code>1..n</code> 的乘积里，因子 2 永远比因子 5 多，所以<strong>尾随零的个数 = 因子 5 的个数</strong>。</p>
<p class="thinking-step">3. 贡献因子 5 的数：5, 10, 15, … 各至少 1 个 5，共 <code>⌊n/5⌋</code> 个「至少一次」；但 25, 50, … 各多贡献一个 5，要再加 <code>⌊n/25⌋</code>；125 再加 <code>⌊n/125⌋</code> …</p>
<p class="thinking-step">4. 公式：<code>ans = ⌊n/5⌋ + ⌊n/25⌋ + ⌊n/125⌋ + …</code>，等价于循环 <code>while n: n//=5; ans+=n</code>。</p>
<p class="thinking-step">5. 验 <code>n=5</code>：<code>⌊5/5⌋=1</code>，其余项为 0 → 1 ✓。<code>n=25</code>：<code>5+1=6</code>（25! 末尾 6 个零）✓。</p>""",
        "code_steps": """<p class="code-step">1. <code>ans = 0</code></p>
<p class="code-step">2. 当 <code>n &gt; 0</code> 时循环：<code>n = n // 5</code>，<code>ans += n</code></p>
<p class="code-step">3. 返回 <code>ans</code></p>""",
        "code_python": """class Solution:
    def trailingZeroes(self, n: int) -> int:
        ans = 0
        while n:
            n //= 5
            ans += n
        return ans""",
        "code_cpp": """class Solution {
public:
    int trailingZeroes(int n) {
        int ans = 0;
        while (n) {
            n /= 5;
            ans += n;
        }
        return ans;
    }
};
// 时间 O(log₅ n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 只算 <code>n / 5</code> 一次就返回：漏掉 <code>25, 50, …</code> 带来的第二个因子 5（应用累加 <code>n/25, n/125…</code> 或 while 写法）。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 去数因子 2 的个数：尾随零由「2 和 5 配对」决定，阶乘里 2 更多，数 2 得不到答案。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 误以为要构造 <code>n!</code> 或字符串反转数末尾零：既慢又溢出，与题意「只问个数」不符。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：无尾随零</div>
    <code>n = 3 → 0</code>（3! = 6）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：首次出现零</div>
    <code>n = 5 → 1</code>（5! = 120）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：n = 0</div>
    <code>n = 0 → 0</code>（0! = 1，循环不进入）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：含 25 的额外因子</div>
    <code>n = 25 → 6</code>（⌊25/5⌋ + ⌊25/25⌋ = 5 + 1）
</div>""",
    },

    "binary-search-tree-iterator": {
        "type": "设计题",
        "difficulty": "中等",
        "frontend_id": "173",
        "title": "二叉搜索树迭代器",
        "time_complexity": "构造 O(h)；每次 <code>next()</code> 均摊 O(1)（每个节点入栈、出栈各一次）；<code>hasNext()</code> O(1)",
        "space_complexity": "O(h)（显式栈最多同时保存一条从根到叶的路径，h 为树高；最坏链状树 O(n)）",
        "description": """<p>实现二叉搜索树迭代器类 <code>BSTIterator</code>，按<strong>中序遍历</strong>顺序依次返回 BST 中的值：</p>
<ul>
<li><code>BSTIterator(TreeNode root)</code> 以 BST 根节点初始化；内部状态等价于「尚未输出的中序序列」的起点。</li>
<li><code>boolean hasNext()</code> 若仍存在下一个中序元素则返回 <code>true</code>，否则 <code>false</code>。</li>
<li><code>int next()</code> 返回当前中序「下一个」节点值，并将迭代器前移一步。</li>
</ul>
<p>题目保证对 <code>next()</code> 的调用在「仍有下一个元素」时总是有效。<code>1 ≤ 节点数 ≤ 10<sup>5</sup></code>，最多 <code>10<sup>5</sup></code> 次 <code>hasNext</code> / <code>next</code>。</p>""",
        "examples": """<div class="example-block">
    <h4>示例</h4>
    <div class="example-input">输入：["BSTIterator","next","next","hasNext","next","hasNext","next","hasNext","next","hasNext"]，参数：[[[7,3,15,null,null,9,20]],[],[],[],[],[],[],[],[],[]]</div>
    <div class="example-output">输出：[null,3,7,true,9,true,15,true,20,false]</div>
    <div class="example-explain">BST 中序为 3 → 7 → 9 → 15 → 20；每次 <code>next()</code> 按序弹出，<code>hasNext()</code> 在还有后继时为 true。树形如：根 7，左 3，右 15（15 的左 9、右 20）。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>stk</code></td><td>stack&lt;TreeNode*&gt;</td><td><b>定义</b>：尚未输出但「下一个就应访问」的节点；栈顶恒为下一次 <code>next()</code> 要弹出的节点<br><b>维护</b>：栈内节点在 BST 上的中序位置都排在已输出部分之后、且彼此保持「下一个候选」关系<br><b>更新</b>：构造与 <code>next()</code> 里调用 <code>_push_left</code> 时沿左链压栈；<code>next()</code> 弹出栈顶后对右子树再压左链</td></tr>
    <tr><td><code>_push_left(node)</code></td><td>过程</td><td><b>定义</b>：从给定 <code>node</code> 起沿 <code>left</code> 向下，把路径上各节点压入 <code>stk</code><br><b>维护</b>：执行后栈顶是「以该子树为界」的中序第一个未访问节点<br><b>更新</b>：<code>while node: stk.push(node); node = node.left</code>；构造时对根调用，<code>next</code> 后对弹出节点的 <code>right</code> 调用</td></tr>
    <tr><td><code>node</code>（<code>next</code> 内）</td><td>TreeNode*</td><td><b>定义</b>：<code>next()</code> 本次要输出值的节点，取自 <code>stk.pop()</code><br><b>维护</b>：弹出前其左子树已全部输出完毕（中序定义）<br><b>更新</b>：返回 <code>node.val</code> 前对其 <code>right</code> 执行 <code>_push_left</code>，把右子树中序段接上</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：构造时把整棵 BST <strong>中序遍历</strong>进数组，<code>next</code> 只是下标 +1——实现简单，但空间 O(n)，节点数 10<sup>5</sup> 时占满内存，不满足进阶 O(h)。</p>
<p class="thinking-step">2. BST 的中序序列就是<strong>升序</strong>；迭代器要做的事等价于「按需产生中序下一个」，而不是一次性算完。</p>
<p class="thinking-step">3. 重复利用 #94 中序迭代：一路向左压栈，弹出即访问，再转向右子树。<strong>区别</strong>是这里不能一次跑完循环，而要卡在「栈非空即可 <code>hasNext</code>、弹出即 <code>next</code>」。</p>
<p class="thinking-step">4. 构造时对 <code>root</code> 做 <code>_push_left</code>，保证首次 <code>next</code> 得到全局最小值（BST 最左）。每次 <code>next</code>：弹出栈顶输出，再对它的右孩子压左链——右子树的中序紧接在当前根之后。</p>
<p class="thinking-step">5. 均摊 O(1)：每个节点最多入栈、出栈各一次，共 n 次 <code>next</code> 总工作量 O(n)；栈深 O(h)。手推示例树：依次 3,7,9,15,20 ✓。</p>""",
        "code_steps": """<p class="code-step">1. <code>BSTIterator.__init__</code>：<code>stk = []</code>，<code>_push_left(root)</code></p>
<p class="code-step">2. <code>_push_left(node)</code>：当 <code>node</code> 非空，压栈并 <code>node = node.left</code></p>
<p class="code-step">3. <code>hasNext()</code>：返回 <code>stk</code> 非空</p>
<p class="code-step">4. <code>next()</code>：<code>node = stk.pop()</code>，<code>_push_left(node.right)</code>，返回 <code>node.val</code></p>""",
        "code_python": """class BSTIterator:
    def __init__(self, root: Optional[TreeNode]):
        self.stk: list[TreeNode] = []
        self._push_left(root)

    def _push_left(self, node: Optional[TreeNode]) -> None:
        while node:
            self.stk.append(node)
            node = node.left

    def next(self) -> int:
        node = self.stk.pop()
        self._push_left(node.right)
        return node.val

    def hasNext(self) -> bool:
        return len(self.stk) > 0""",
        "code_cpp": """class BSTIterator {
    vector<TreeNode*> stk;

    void pushLeft(TreeNode* node) {
        while (node) {
            stk.push_back(node);
            node = node->left;
        }
    }

public:
    BSTIterator(TreeNode* root) {
        pushLeft(root);
    }

    int next() {
        TreeNode* node = stk.back();
        stk.pop_back();
        pushLeft(node->right);
        return node->val;
    }

    bool hasNext() {
        return !stk.empty();
    }
};
// 构造 O(h)，n 次 next 均摊 O(1)，空间 O(h)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 构造时一次性中序填满数组：能通过用例，但空间 O(n)，与进阶 O(h) 要求不符，且大树下内存压力大。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> <code>next()</code> 弹出后忘记对<strong>右子树</strong> <code>pushLeft</code>：后续 <code>next</code> 会漏掉右子树中序段，顺序错乱。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 把中序迭代写成「只有一路向左、从不弹栈输出」的单次循环套进类里：状态不好拆分；应明确栈顶即「下一个答案」，弹栈与压右左链只在 <code>next</code> 发生。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单节点</div>
    <code>root = [5] → next=5，hasNext=false</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：只有左链（降序插入退化）</div>
    <code>root = [3,2,null,1] → 中序 1,2,3，三次 next 后 hasNext=false</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：官方示例</div>
    <code>root = [7,3,15,null,null,9,20] → 3,7,9,15,20</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：连续 hasNext 与 next 交错</div>
    多次 <code>hasNext()</code> 不应改变状态；仅在 <code>next()</code> 时栈变化。
</div>""",
    },

    "majority-element": {
        "type": "摩尔投票",
        "difficulty": "简单",
        "frontend_id": "169",
        "title": "多数元素",
        "time_complexity": "O(n)（一趟扫描数组，每个元素常数时间更新计数）",
        "space_complexity": "O(1)（除输入外只维护候选者与票数两个标量；哈希计数需 O(k) 额外空间，k 为不同元素个数）",
        "description": """<p>给定一个大小为 <code>n</code> 的数组 <code>nums</code>，返回其中的多数元素。多数元素是指在数组中出现次数 <strong>大于</strong> <code>⌊n/2⌋</code> 的元素。</p>
<p>你可以假设数组是非空的，并且给定的数组总是存在多数元素。</p>
<p><code>1 &lt;= n &lt;= 5 × 10<sup>4</sup></code>，<code>-10<sup>9</sup> &lt;= nums[i] &lt;= 10<sup>9</sup></code></p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：nums = [3,2,3]</div>
    <div class="example-output">输出：3</div>
    <div class="example-explain">3 出现 2 次，超过 ⌊3/2⌋=1，是多数元素。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：nums = [2,2,1,1,1,2,2]</div>
    <div class="example-output">输出：2</div>
    <div class="example-explain">2 出现 4 次，超过 ⌊7/2⌋=3。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>candidate</code></td><td>int</td><td><b>定义</b>：当前「多数票」押注的元素值；遍历结束后在题设保证存在唯一多数元素时，即为所求答案<br><b>维护</b>：仅在 <code>count == 0</code> 时更换人选，否则沿用当前候选<br><b>更新</b>：票数归零时 <code>candidate = nums[i]</code>，否则不因见到其他值而轻易改选（交给 <code>count</code> 消长）</td></tr>
    <tr><td><code>count</code></td><td>int</td><td><b>定义</b>：当前候选相对「假想对手」的净票数（同值 +1，异值 −1）<br><b>维护</b>：初值 0；与 <code>candidate</code> 成对出现，<code>count==0</code> 表示上一轮「两派」完全抵消，需要重新提名<br><b>更新</b>：若 <code>nums[i] == candidate</code> 则 <code>count += 1</code>，否则 <code>count -= 1</code></td></tr>
    <tr><td><code>i</code></td><td>int / 游标</td><td><b>定义</b>：从左到右扫描 <code>nums</code> 的下标<br><b>维护</b>：每轮处理恰好一个 <code>nums[i]</code>，保证每个元素参与一次投票<br><b>更新</b>：<code>i</code> 自 0 增至 <code>n-1</code>，循环结束返回 <code>candidate</code></td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：两层循环数每个值出现次数，或排序后取中间下标 <code>nums[n//2]</code>——可行但排序 O(n log n)，双计数最坏 O(n²)。</p>
<p class="thinking-step">2. 哈希表 <code>freq[x]</code> 统计频次，边扫边更新，一旦某值计数 <code>&gt; n//2</code> 即可提前返回——时间 O(n)，空间 O(k)，k 为不同元素个数，未满足进阶 O(1) 空间。</p>
<p class="thinking-step">3. 找规律：多数元素票数严格过半，与其它所有元素「一对一消掉」后仍会剩余。想象两派对决：不同值相遇就同归于尽（count−1），同党相遇则势力 +1（count+1）；整局结束后还在台上的党派首领就是多数元素。</p>
<p class="thinking-step">4. 这就是 Boyer–Moore 投票：维护候选 <code>candidate</code> 与净票 <code>count</code>。<code>count==0</code> 时把当前元素设为新人；否则与候选相同则 +1，不同则 −1。手推 <code>[2,2,1,1,1,2,2]</code>：最终 candidate=2。</p>
<p class="thinking-step">5. 本题保证<strong>一定存在</strong>多数元素，故一趟结束无需再验证频次；若只是「可能存在」的变种，扫完后还需再数一遍 candidate 确认。</p>""",
        "code_steps": """<p class="code-step">1. <code>candidate = 0</code>，<code>count = 0</code>（初值任意，首轮 <code>count==0</code> 会立刻吸纳 <code>nums[0]</code>）</p>
<p class="code-step">2. 遍历每个 <code>num in nums</code>：若 <code>count == 0</code>，令 <code>candidate = num</code></p>
<p class="code-step">3. 若 <code>num == candidate</code> 则 <code>count += 1</code>，否则 <code>count -= 1</code></p>
<p class="code-step">4. 循环结束后返回 <code>candidate</code>（本题无需二次计数）</p>""",
        "code_python": """class Solution:
    def majorityElement(self, nums: list[int]) -> int:
        candidate = 0
        count = 0
        for num in nums:
            if count == 0:
                candidate = num
            count += 1 if num == candidate else -1
        return candidate""",
        "code_cpp": """class Solution {
public:
    int majorityElement(vector<int>& nums) {
        int candidate = 0;
        int count = 0;
        for (int num : nums) {
            if (count == 0) {
                candidate = num;
            }
            count += (num == candidate) ? 1 : -1;
        }
        return candidate;
    }
};
// 时间 O(n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 把「超过一半」理解成 <code>&gt;= n/2</code>：必须是 <strong>严格大于</strong> <code>⌊n/2⌋</code>；本题保证存在，否则哈希或二次验证都需谨慎。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 在<strong>不保证存在多数元素</strong>的题里直接返回 <code>candidate</code>：投票结束后再扫一遍确认 <code>candidate</code> 频次 &gt; n/2。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 先写 <code>count -= 1</code> 再判断 <code>count == 0</code> 换候选，顺序写反会导致漏提名；推荐标准写法：<code>count==0</code> 先换候选，再按是否同值更新 <code>count</code>。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单元素</div>
    <code>nums = [1] → 1</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：全部相同</div>
    <code>nums = [5,5,5,5] → 5</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：两值对峙多数派明确</div>
    <code>nums = [3,2,3] → 3</code>（官方示例 1）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：交错出现但票数过半</div>
    <code>nums = [2,2,1,1,1,2,2] → 2</code>（官方示例 2）
</div>""",
    },

    "word-break": {
        "type": "一维DP",
        "difficulty": "中等",
        "frontend_id": "139",
        "title": "单词拆分",
        "time_complexity": "O(n² × L)（n 为串长，L 为字典单词最大长度；子串判等每次 O(L)）",
        "space_complexity": "O(n + M)（dp 数组 O(n)，字典哈希集 O(M)）",
        "description": """<p>给你一个字符串 <code>s</code> 和一个字符串列表 <code>wordDict</code> 作为字典。如果可以利用字典中出现的一个或多个单词拼接出 <code>s</code> 则返回 <code>true</code>。</p>
<p><strong>注意：</strong>不要求字典中出现的单词全部都使用，并且字典中的单词可以重复使用。</p>
<p><code>1 &lt;= s.length &lt;= 300</code>，<code>1 &lt;= wordDict.length &lt;= 1000</code>，<code>1 &lt;= wordDict[i].length &lt;= 20</code>，<code>s</code> 与词典项仅由小写英文字母组成，词典中单词互不相同。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：s = "leetcode", wordDict = ["leet","code"]</div>
    <div class="example-output">输出：true</div>
    <div class="example-explain">由 <code>"leet"</code> 与 <code>"code"</code> 拼接而成。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：s = "applepenapple", wordDict = ["apple","pen"]</div>
    <div class="example-output">输出：true</div>
    <div class="example-explain">由 <code>"apple" "pen" "apple"</code> 拼接；词典单词可重复使用。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：s = "catsandog", wordDict = ["cats","dog","sand","and","cat"]</div>
    <div class="example-output">输出：false</div>
    <div class="example-explain">无法用给定单词拼出整串。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>word_set</code></td><td>set[str]</td><td><b>定义</b>：字典 <code>wordDict</code> 转成的集合，用于 O(1) 判断某子串是否在词典中<br><b>维护</b>：构造后只读，遍历过程中不变<br><b>更新</b>：预处理 <code>word_set = set(wordDict)</code> 一次性建成</td></tr>
    <tr><td><code>dp[i]</code></td><td>bool[n+1]</td><td><b>定义</b>：<code>s[0:i)</code>（长度为 <code>i</code> 的前缀）能否被词典单词<strong>顺序拼接</strong>成整段<br><b>维护</b>：<code>dp[0]=True</code>（空前缀）；目标答案为 <code>dp[n]</code>，<code>n=len(s)</code><br><b>更新</b>：枚举最后一段左端点 <code>j</code>：若 <code>dp[j]</code> 且 <code>s[j:i]</code> ∈ <code>word_set</code>，则令 <code>dp[i]=True</code></td></tr>
    <tr><td><code>i</code> / <code>j</code></td><td>int</td><td><b>定义</b>：<code>i</code> 为当前考察的前缀右边界（不含），<code>j</code> 为「最后一段单词」的起始下标<br><b>维护</b>：外层 <code>i</code> 从 1 增至 <code>n</code>；内层 <code>j</code> 从 0 到 <code>i-1</code><br><b>更新</b>：找到任一合法 <code>j</code> 即可置 <code>dp[i]</code>，不必枚举全部切法</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：回溯枚举 <code>s</code> 上所有切分点，检查每一段是否都在词典里——指数级分支（切点组合），<code>n≤300</code> 会 TLE。</p>
<p class="thinking-step">2. 重复在哪里？判断「<code>s[i:]</code> 能否拼好」时，先试某段 <code>w</code> 再递归余下后缀——同一后缀被不同前缀重复求解，应记忆化而非裸 DFS。</p>
<p class="thinking-step">3. 转化：只问「能否」，不必输出方案。定义 <code>dp[i]</code> = 前缀 <code>s[0:i)</code> 可否被拼接。若存在切分点 <code>j</code> 使 <code>dp[j]</code> 为真且尾段 <code>s[j:i]</code> 是词典词，则 <code>dp[i]</code> 为真——典型一维 DP。</p>
<p class="thinking-step">4. 手推 <code>s="leetcode"</code>，词典 <code>leet, code</code>：<code>dp[0]=True</code>；<code>i=4</code> 时 <code>j=0</code>，<code>"leet"</code> 在集内 → <code>dp[4]=True</code>；<code>i=8</code> 时 <code>j=4</code>，<code>"code"</code> 在集内且 <code>dp[4]</code> → <code>dp[8]=True</code>。</p>
<p class="thinking-step">5. 反面 <code>catsandog</code>：虽有 <code>cat/sand</code> 等词，但不存在让<strong>整串</strong>结束的切法（经典迷惑：<code>cats+and+og</code> 中 <code>og</code> 不在词典），<code>dp[n]</code> 保持 false。</p>""",
        "code_steps": """<p class="code-step">1. <code>word_set = set(wordDict)</code>，<code>n = len(s)</code>，<code>dp = [False] * (n + 1)</code>，<code>dp[0] = True</code></p>
<p class="code-step">2. 对 <code>i</code> 从 1 到 <code>n</code>：初始化 <code>dp[i] = False</code>（若找到合法切分再置真）</p>
<p class="code-step">3. 内层 <code>j</code> 从 0 到 <code>i-1</code>：若 <code>not dp[j]</code> 跳过；否则检查 <code>s[j:i] in word_set</code></p>
<p class="code-step">4. 若子串在词典中：<code>dp[i] = True</code> 并 <code>break</code>（本题只需判断存在性）</p>
<p class="code-step">5. 返回 <code>dp[n]</code></p>""",
        "code_python": """class Solution:
    def wordBreak(self, s: str, wordDict: List[str]) -> bool:
        word_set = set(wordDict)
        n = len(s)
        dp = [False] * (n + 1)
        dp[0] = True
        for i in range(1, n + 1):
            for j in range(i):
                if not dp[j]:
                    continue
                if s[j:i] in word_set:
                    dp[i] = True
                    break
        return dp[n]""",
        "code_cpp": """class Solution {
public:
    bool wordBreak(string s, vector<string>& wordDict) {
        unordered_set<string> wordSet(wordDict.begin(), wordDict.end());
        int n = s.size();
        vector<bool> dp(n + 1, false);
        dp[0] = true;
        for (int i = 1; i <= n; ++i) {
            for (int j = 0; j < i; ++j) {
                if (!dp[j]) continue;
                if (wordSet.count(s.substr(j, i - j))) {
                    dp[i] = true;
                    break;
                }
            }
        }
        return dp[n];
    }
};
// 时间 O(n²·L)，空间 O(n + |wordDict|)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 下标与长度混淆：<code>dp[i]</code> 表示<strong>长度为 i</strong> 的前缀 <code>s[0:i)</code>，不是「第 i 个字符」；答案应读 <code>dp[len(s)]</code>，不是 <code>dp[n-1]</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记 <code>dp[0]=True</code>：空前缀是合法起点，否则任何整词匹配都无法从 <code>j=0</code> 转移。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 误以为词典单词必须各用一次：题目允许重复与未使用；只需存在一种拼接方式，与 Word Break II 求全部方案不同。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：整串即一个词</div>
    <code>s = "a", wordDict = ["a"] → true</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：重复使用同一词</div>
    <code>s = "aaaa", wordDict = ["aa"] → true</code>（<code>aa+aa</code>）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：无解但有前缀词</div>
    <code>s = "catsandog" → false</code>（官方示例 3）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：长串由多段拼成</div>
    <code>s = "applepenapple" → true</code>（官方示例 2）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：词典不含任何子串</div>
    <code>s = "ab", wordDict = ["cd"] → false</code>
</div>""",
    },

    "word-break-ii": {
        "type": "回溯",
        "difficulty": "困难",
        "frontend_id": "140",
        "title": "单词拆分 II",
        "time_complexity": "O(N² · M) 枚举切点 + 输出规模（最坏 O(n · 2ⁿ) 种句子；|s|≤20 可接受）",
        "space_complexity": "O(N² · M)（记忆化存每个后缀的全部句子；M 为词典单词总长上界）",
        "description": """<p>给定一个字符串 <code>s</code> 和一个字符串字典 <code>wordDict</code>，在 <code>s</code> 中插入空格来构建句子，使句子中所有单词都在词典中。<strong>以任意顺序</strong>返回所有这些可能的句子。</p>
<p><strong>注意：</strong>词典中的同一个单词可能在分段中被重复使用多次；词典内单词互不相同。</p>
<p><code>1 &lt;= s.length &lt;= 20</code>，<code>1 &lt;= wordDict.length &lt;= 1000</code>，<code>1 &lt;= wordDict[i].length &lt;= 10</code>，<code>s</code> 与词典项仅由小写英文字母组成。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：s = "catsanddog", wordDict = ["cat","cats","and","sand","dog"]</div>
    <div class="example-output">输出：["cats and dog","cat sand dog"]</div>
    <div class="example-explain">两种合法切分：<code>cats|and|dog</code> 与 <code>cat|sand|dog</code>。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：s = "pineapplepenapple", wordDict = ["apple","pen","applepen","pine","pineapple"]</div>
    <div class="example-output">输出：["pine apple pen apple","pineapple pen apple","pine applepen apple"]</div>
    <div class="example-explain">词典词可重复出现在方案中（如两个 <code>apple</code>）。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：s = "catsandog", wordDict = ["cats","dog","sand","and","cat"]</div>
    <div class="example-output">输出：[]</div>
    <div class="example-explain">无完整切分方案（与 #139 判断为 false 的同一串）。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>word_set</code></td><td>set[str]</td><td><b>定义</b>：词典转集合，O(1) 判断某子串是否为整词<br><b>维护</b>：构造后只读<br><b>更新</b>：<code>word_set = set(wordDict)</code> 预处理一次</td></tr>
    <tr><td><code>memo[i]</code></td><td>dict[int, list[str]]</td><td><b>定义</b>：子串 <code>s[i:]</code> 能形成的<strong>全部</strong>句子列表（各词间已含单空格）<br><b>维护</b>：仅当某 <code>i</code> 首次展开完毕才写入，避免重复 DFS 同一后缀<br><b>更新</b>：<code>dfs(i)</code> 结束时 <code>memo[i] = 本层拼出的 sentences</code>；无解后缀记 <code>[]</code> 亦缓存</td></tr>
    <tr><td><code>i</code> / <code>j</code></td><td>int</td><td><b>定义</b>：<code>i</code> 为当前待切后缀起点；<code>j</code> 为「第一段词」的右边界（不含）<br><b>维护</b>：每选中合法词 <code>s[i:j]</code> 后子问题从 <code>dfs(j)</code> 继续<br><b>更新</b>：内层枚举 <code>j</code>，仅 <code>s[i:j] in word_set</code> 才拼接 <code>词 + 空格 + 后缀句</code></td></tr>
    <tr><td><code>sentences</code></td><td>list[str]</td><td><b>定义</b>：<code>dfs(i)</code> 当次调用返回的、以 <code>s[i:]</code> 为 remainder 的全部完整句子<br><b>维护</b>：由首词与 <code>memo[j]</code>（或 <code>dfs(j)</code>）笛卡尔式拼接而得<br><b>更新</b>：<code>i==n</code> 时返回 <code>[""]</code> 作为空后缀占位，便于上层拼接</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：回溯每一刀是否落在合法词边界上，凑齐整条路径后压成一句——与 #131 分割回文串同形，但合法性改成「段 ∈ 词典」；须收集<strong>所有</strong>方案，不能只求真。</p>
<p class="thinking-step">2. 重复在哪里？不同前缀切法会反复求解「<code>s[k:]</code> 能拼成哪些句子？」——同一后缀状态应记忆化，而非裸回溯指数爆炸。</p>
<p class="thinking-step">3. 与 #139 关系：#139 用 <code>dp[i]=bool</code> 只问「前缀可否」；本题要列出句子，令 <code>memo[i] = list[str]</code> 表示后缀 <code>s[i:]</code> 的全部句子，由首词 + 递归子后缀拼接。</p>
<p class="thinking-step">4. 手推 <code>s="catsanddog"</code>：<code>dfs(0)</code> 先试 <code>"cats"</code> → <code>dfs(7)</code> 得 <code>"and dog"</code> → <code>"cats and dog"</code>；再试 <code>"cat"</code> → <code>dfs(3)</code> 经 <code>"sand"</code>、<code>"dog"</code> 得 <code>"cat sand dog"</code>。两路径互不干扰因 <code>memo</code> 缓存各起点。</p>
<p class="thinking-step">5. <code>|s|≤20</code> 保证输出与搜索可控；若忘记缓存或拼接空格，易 WA/TLE。</p>""",
        "code_steps": """<p class="code-step">1. <code>word_set = set(wordDict)</code>，<code>n = len(s)</code>，<code>memo: dict[int, list[str]] = {}</code></p>
<p class="code-step">2. 定义 <code>dfs(i)</code>：若 <code>i in memo</code> 直接返回；若 <code>i == n</code> 返回 <code>[""]</code></p>
<p class="code-step">3. 初始化本层 <code>res = []</code>，<code>j</code> 从 <code>i+1</code> 到 <code>n</code>，令 <code>word = s[i:j]</code></p>
<p class="code-step">4. 若 <code>word not in word_set</code> 跳过；否则对 <code>dfs(j)</code> 的每个后缀句 <code>tail</code>，拼接 <code>word + (" " + tail if tail else "")</code> 加入 <code>res</code></p>
<p class="code-step">5. <code>memo[i] = res</code> 并返回；入口 <code>return dfs(0)</code></p>""",
        "code_python": """class Solution:
    def wordBreak(self, s: str, wordDict: List[str]) -> List[str]:
        word_set = set(wordDict)
        n = len(s)
        memo: dict[int, list[str]] = {}

        def dfs(i: int) -> list[str]:
            if i in memo:
                return memo[i]
            if i == n:
                return [""]
            res: list[str] = []
            for j in range(i + 1, n + 1):
                word = s[i:j]
                if word not in word_set:
                    continue
                for tail in dfs(j):
                    sent = word if not tail else f"{word} {tail}"
                    res.append(sent)
            memo[i] = res
            return res

        return dfs(0)""",
        "code_cpp": """class Solution {
public:
    vector<string> wordBreak(string s, vector<string>& wordDict) {
        unordered_set<string> wordSet(wordDict.begin(), wordDict.end());
        int n = s.size();
        unordered_map<int, vector<string>> memo;

        function<vector<string>(int)> dfs = [&](int i) -> vector<string> {
            if (memo.count(i)) return memo[i];
            if (i == n) return {""};
            vector<string> res;
            for (int j = i + 1; j <= n; ++j) {
                string word = s.substr(i, j - i);
                if (!wordSet.count(word)) continue;
                for (const string& tail : dfs(j)) {
                    if (tail.empty()) res.push_back(word);
                    else res.push_back(word + " " + tail);
                }
            }
            return memo[i] = res;
        };

        return dfs(0);
    }
};
// 时间：输出规模 × 切点枚举；空间：memo + 答案""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 照搬 #139 只返回 <code>bool</code>：本题要<strong>列出全部句子</strong>，状态应是「后缀 → 句子列表」而非单个真假。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 拼接空格：空后缀 <code>tail==""</code> 时不能再加前导空格，否则多一个空格导致与判题不一致。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 未记忆化：同一 <code>i</code> 会被多种首词重复展开，<code>|s|≤20</code> 时仍可能 TLE；务必 <code>memo[i]</code> 缓存含空列表的结果。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：无解</div>
    <code>s = "catsandog" → []</code>（官方示例 3）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：整串一词</div>
    <code>s = "a", wordDict = ["a"] → ["a"]</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：前缀重叠词</div>
    <code>cat / cats 同时存在 → 分支互不剪枝，答案含多句</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：重复用同一词典词</div>
    <code>pineapplepenapple → 方案中可出现两个 apple</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：最长 |s|=20</div>
    <code>依赖 memo，避免对同一后缀裸 DFS</code>
</div>""",
    },

    "simplify-path": {
        "type": "栈",
        "difficulty": "中等",
        "frontend_id": "71",
        "title": "简化路径",
        "time_complexity": "O(n)",
        "space_complexity": "O(n)",
        "description": """<p>给你一个字符串 <code>path</code>，表示指向某一文件或目录的 Unix 风格<strong>绝对路径</strong>（以 <code>'/'</code> 开头），请你将其转化为<strong>更加简洁的规范路径</strong>。</p>
<p>Unix 规则简要：</p>
<ul>
<li><code>'.'</code> 表示当前目录；<code>'..'</code> 表示上一级（父目录）。</li>
<li>任意多个连续斜杠视为单个 <code>'/'</code>。</li>
<li><code>'...'</code> 等多点形式是合法目录名，不是 <code>'..'</code>。</li>
</ul>
<p>返回路径须以 <code>'/'</code> 开头、目录间仅一个斜杠、末尾无多余斜杠，且不含 <code>'.'</code> / <code>'..'</code> 分量。</p>
<p><code>1 &lt;= path.length &lt;= 3000</code></p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：path = "/home/"</div>
    <div class="example-output">输出："/home"</div>
    <div class="example-explain">删除尾随斜杠。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：path = "/home//foo/"</div>
    <div class="example-output">输出："/home/foo"</div>
    <div class="example-explain">连续斜杠合并为一个。</div>
</div>
<div class="example-block">
    <h4>示例 3</h4>
    <div class="example-input">输入：path = "/home/user/Documents/../Pictures"</div>
    <div class="example-output">输出："/home/user/Pictures"</div>
    <div class="example-explain"><code>..</code> 回退一级，去掉 <code>Documents</code>。</div>
</div>
<div class="example-block">
    <h4>示例 4</h4>
    <div class="example-input">输入：path = "/../"</div>
    <div class="example-output">输出："/"</div>
    <div class="example-explain">已在根目录，无法再向上一级。</div>
</div>
<div class="example-block">
    <h4>示例 5</h4>
    <div class="example-input">输入：path = "/.../a/../b/c/../d/./"</div>
    <div class="example-output">输出："/.../b/d"</div>
    <div class="example-explain"><code>...</code> 是合法目录名，不是 <code>..</code>。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>stk</code></td><td>list / stack</td><td><b>定义</b>：从根到当前位置的路径上，各层目录名（不含斜杠）<br><b>维护</b>：栈底是根下第一层目录，栈顶是当前最深目录<br><b>更新</b>：遇普通目录名 <code>push</code>；遇 <code>..</code> 且栈非空则 <code>pop</code>；遇 <code>.</code> 或空串不操作</td></tr>
    <tr><td><code>part</code></td><td>str</td><td><b>定义</b>：按 <code>'/'</code> 切分后当前处理的一个路径分量<br><b>维护</b>：从左到右依次处理每个非空逻辑段（空段来自连续斜杠）<br><b>更新</b>：每轮循环取下一个 <code>part</code>，严格用 <code>==</code> 区分 <code>..</code> 与 <code>...</code></td></tr>
    <tr><td><code>parts</code></td><td>list[str]</td><td><b>定义</b>：<code>path.split('/')</code> 得到的片段序列<br><b>维护</b>：首元素因绝对路径常为 <code>''</code>，遍历时跳过空串即可<br><b>更新</b>：一次性切分，不在此步做 <code>..</code> 语义</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力思路：按规则手写状态机，遇到 <code>..</code> 就字符串里找上一段目录删掉——要处理尾随斜杠、连续斜杠、根边界，字符串反复切片拼接，又慢又易错。</p>
<p class="thinking-step">2. 重复在哪里？每次 <code>..</code> 都是「撤销最近进入的一层目录」——后进先出，和括号匹配一样，天然是栈。</p>
<p class="thinking-step">3. 先把 <code>path</code> 按 <code>'/'</code> 切开，连续斜杠会产生空串，直接跳过；<code>.</code> 表示留在当前层，也跳过；普通名字入栈；<code>..</code> 则栈非空时弹出栈顶（根目录不能再退）。</p>
<p class="thinking-step">4. 手推 <code>/home/user/Documents/../Pictures</code>：栈依次 <code>home → user → Documents</code>，<code>..</code> 弹出 <code>Documents</code>，再入 <code>Pictures</code>，拼接得 <code>/home/user/Pictures</code>。</p>
<p class="thinking-step">5. 最后用 <code>'/' + '/'.join(stk)</code> 输出；栈空表示只有根，返回 <code>'/'</code>。每个字符参与切分与入栈出栈各常数次，总 O(n)。</p>""",
        "code_steps": """<p class="code-step">1. <code>parts = path.split('/')</code>，初始化空栈 <code>stk = []</code></p>
<p class="code-step">2. 遍历每个 <code>part</code>：若 <code>part == ''</code> 或 <code>part == '.'</code>，<code>continue</code></p>
<p class="code-step">3. 若 <code>part == '..'</code>：若 <code>stk</code> 非空则 <code>stk.pop()</code>（根目录不 pop）</p>
<p class="code-step">4. 否则（普通目录名，含 <code>...</code> 等）：<code>stk.append(part)</code></p>
<p class="code-step">5. 返回 <code>'/' + '/'.join(stk)</code>（<code>stk</code> 空时即为 <code>'/'</code>）</p>""",
        "code_python": """class Solution:
    def simplifyPath(self, path: str) -> str:
        stk: list[str] = []
        for part in path.split('/'):
            if not part or part == '.':
                continue
            if part == '..':
                if stk:
                    stk.pop()
            else:
                stk.append(part)
        return '/' + '/'.join(stk)""",
        "code_cpp": """class Solution {
public:
    string simplifyPath(string path) {
        vector<string> stk;
        string part;
        stringstream ss(path);
        while (getline(ss, part, '/')) {
            if (part.empty() || part == ".") continue;
            if (part == "..") {
                if (!stk.empty()) stk.pop_back();
            } else {
                stk.push_back(part);
            }
        }
        string res = "/";
        for (size_t i = 0; i < stk.size(); ++i) {
            if (i) res += "/";
            res += stk[i];
        }
        return res.empty() ? "/" : res;
    }
};
// 时间 O(n)，空间 O(n)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 把 <code>...</code> 当成 <code>..</code>：必须用 <code>part == ".."</code> 精确匹配，不能用前缀或点数判断。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 根目录再 <code>..</code>：栈已空时不能再 pop，结果应仍为 <code>/</code>，不能变成空串。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 拼接结果多写尾随斜杠：规范路径除单独的 <code>/</code> 外，末尾不能带 <code>/</code>；用 <code>join</code> 而非手动在每项后加斜杠。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：仅根目录</div>
    <code>path = "/" → "/"</code>
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：根上无法回退</div>
    <code>path = "/../" → "/"</code>（官方示例 4）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：多点目录名</div>
    <code>path = "/.../a/../b/c/../d/./" → "/.../b/d"</code>（官方示例 5）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：连续斜杠与尾随斜杠</div>
    <code>path = "/home//foo/" → "/home/foo"</code>（官方示例 1、2）
</div>""",
    },

    "set-matrix-zeroes": {
        "type": "矩阵操作",
        "difficulty": "中等",
        "frontend_id": "73",
        "title": "矩阵置零",
        "time_complexity": "O(m × n)",
        "space_complexity": "O(1)（不计输入）",
        "description": """<p>给定一个 <code>m × n</code> 的矩阵，如果一个元素为 <strong>0</strong>，则将其所在<strong>行和列</strong>的所有元素都设为 <strong>0</strong>。请使用<strong><a href="https://baike.baidu.com/item/%E5%8E%9F%E5%9C%B0%E7%AE%97%E6%B3%95" target="_blank">原地</a></strong>算法。</p>
<p><code>1 &lt;= m, n &lt;= 200</code>，元素取值在 32 位有符号整数范围内。</p>""",
        "examples": """<div class="example-block">
    <h4>示例 1</h4>
    <div class="example-input">输入：matrix = [[1,1,1],[1,0,1],[1,1,1]]</div>
    <div class="example-output">输出：[[1,0,1],[0,0,0],[1,0,1]]</div>
    <div class="example-explain">中间 <code>0</code> 使第 2 行、第 2 列全部置零。</div>
</div>
<div class="example-block">
    <h4>示例 2</h4>
    <div class="example-input">输入：matrix = [[0,1,2,0],[3,4,5,2],[1,3,1,5]]</div>
    <div class="example-output">输出：[[0,0,0,0],[0,4,5,0],[0,3,1,0]]</div>
    <div class="example-explain">首行、末列原本就有 <code>0</code>，扩散后整行整列变零。</div>
</div>""",
        "var_semantics": """<table class="var-table">
    <thead><tr><th>变量</th><th>类型</th><th>语义（三句法）</th></tr></thead>
    <tbody>
    <tr><td><code>matrix[i][0]</code></td><td>int（复用）</td><td><b>定义</b>：第 <code>i</code> 行最左格，扫描阶段同时是真实元素；标记阶段表示「第 <code>i</code> 行是否需要整行置零」<br><b>维护</b>：内层扫描发现 <code>matrix[i][j]==0</code> 时置 <code>matrix[i][0]=0</code>（<code>i≥1</code>）<br><b>更新</b>：第二遍若 <code>matrix[i][0]==0</code> 则将该行 <code>j=1..n-1</code> 清零；最后若 <code>col0</code> 再清整列 0</td></tr>
    <tr><td><code>matrix[0][j]</code></td><td>int（复用）</td><td><b>定义</b>：第 <code>j</code> 列最上格，扫描阶段是真实元素；标记阶段表示「第 <code>j</code> 列是否需要整列置零」<br><b>维护</b>：内层发现 <code>matrix[i][j]==0</code> 时置 <code>matrix[0][j]=0</code>（<code>j≥1</code>）<br><b>更新</b>：第二遍若 <code>matrix[0][j]==0</code> 则将该列 <code>i=1..m-1</code> 清零；最后若 <code>row0</code> 再清整行 0</td></tr>
    <tr><td><code>row0</code></td><td>bool</td><td><b>定义</b>：第一行在<strong>原始</strong>矩阵中是否曾出现 <code>0</code><br><b>维护</b>：首行不能单靠 <code>matrix[0][j]</code> 当标记（会与列标记互相覆盖），故用独立布尔量<br><b>更新</b>：预处理扫 <code>matrix[0][j]</code> 得到；所有内层操作完成后，若真则把第一行全部置 <code>0</code></td></tr>
    <tr><td><code>col0</code></td><td>bool</td><td><b>定义</b>：第一列在原始矩阵中是否曾出现 <code>0</code><br><b>维护</b>：与 <code>row0</code> 对称，保护第一列不被 <code>matrix[i][0]</code> 行标记误伤<br><b>更新</b>：预处理扫 <code>matrix[i][0]</code> 得到；最后若真则把第一列全部置 <code>0</code></td></tr>
    <tr><td><code>i, j</code></td><td>int</td><td><b>定义</b>：矩阵下标，<code>m=len(matrix)</code>，<code>n=len(matrix[0])</code><br><b>维护</b>：标记扫描只走 <code>i=1..m-1, j=1..n-1</code>，避免用尚未稳定的首行首列当依据<br><b>更新</b>：双重循环递增，驱动「找零 → 打标记 → 按标记清零」三阶段</td></tr>
    </tbody>
</table>""",
        "thinking_steps": """<p class="thinking-step">1. 暴力：先扫一遍把所有该清零的行列坐标放进两个集合，第二遍按集合改矩阵——正确，但需要 <code>O(m+n)</code> 额外空间，进阶要求还要压到 <code>O(1)</code>。</p>
<p class="thinking-step">2. 重复在哪里？每个 <code>0</code> 都在重复声明「我这一行、这一列都要变零」——信息可以压缩成「哪些行、哪些列需要清零」两个 bitmask；在 <code>m,n≤200</code> 时甚至可以用整型位集，但题目更经典的写法是<strong>复用矩阵 的第一行和第一列</strong>当标记数组。</p>
<p class="thinking-step">3. 陷阱：若第一行/第一列本身就有 <code>0</code>，它们的标记格会被提前污染。做法是先单独用 <code>row0</code>、<code>col0</code> 记录首行首列是否该清零，内层只从 <code>(1,1)</code> 扫描，用 <code>matrix[i][0]</code>、<code>matrix[0][j]</code> 记录第 <code>i</code> 行、第 <code>j</code> 列是否要清零。</p>
<p class="thinking-step">4. 手推示例 1：仅 <code>matrix[1][1]=0</code>，标记后 <code>matrix[1][0]=0</code>、<code>matrix[0][1]=0</code>；按行标记清第 2 行，按列标记清第 2 列，首行首列无 <code>row0/col0</code>，得到目标矩阵。</p>
<p class="thinking-step">5. 三阶段顺序不能乱：① 记录 <code>row0/col0</code> → ② 内层扫 <code>0</code> 写标记 → ③ 按标记清内部 → ④ 最后处理首行首列。遍历时若边扫边立刻清零，会把尚未扫描到的真实 <code>0</code>「抹掉」，漏标行列。</p>""",
        "code_steps": """<p class="code-step">1. <code>m, n = len(matrix), len(matrix[0])</code>；扫描第一行得 <code>row0</code>，扫描第一列得 <code>col0</code></p>
<p class="code-step">2. 对 <code>i=1..m-1, j=1..n-1</code>：若 <code>matrix[i][j]==0</code>，令 <code>matrix[i][0]=0</code> 且 <code>matrix[0][j]=0</code></p>
<p class="code-step">3. 对 <code>i=1..m-1</code>：若 <code>matrix[i][0]==0</code>，将该行 <code>j=1..n-1</code> 全部置 <code>0</code></p>
<p class="code-step">4. 对 <code>j=1..n-1</code>：若 <code>matrix[0][j]==0</code>，将该列 <code>i=1..m-1</code> 全部置 <code>0</code></p>
<p class="code-step">5. 若 <code>row0</code> 则清零第一行；若 <code>col0</code> 则清零第一列（原地修改，无返回值）</p>""",
        "code_python": """class Solution:
    def setZeroes(self, matrix: List[List[int]]) -> None:
        m, n = len(matrix), len(matrix[0])
        row0 = any(matrix[0][j] == 0 for j in range(n))
        col0 = any(matrix[i][0] == 0 for i in range(m))
        for i in range(1, m):
            for j in range(1, n):
                if matrix[i][j] == 0:
                    matrix[i][0] = 0
                    matrix[0][j] = 0
        for i in range(1, m):
            if matrix[i][0] == 0:
                for j in range(1, n):
                    matrix[i][j] = 0
        for j in range(1, n):
            if matrix[0][j] == 0:
                for i in range(1, m):
                    matrix[i][j] = 0
        if row0:
            for j in range(n):
                matrix[0][j] = 0
        if col0:
            for i in range(m):
                matrix[i][0] = 0""",
        "code_cpp": """class Solution {
public:
    void setZeroes(vector<vector<int>>& matrix) {
        int m = matrix.size(), n = matrix[0].size();
        bool row0 = false, col0 = false;
        for (int j = 0; j < n; ++j)
            if (matrix[0][j] == 0) row0 = true;
        for (int i = 0; i < m; ++i)
            if (matrix[i][0] == 0) col0 = true;
        for (int i = 1; i < m; ++i) {
            for (int j = 1; j < n; ++j) {
                if (matrix[i][j] == 0) {
                    matrix[i][0] = 0;
                    matrix[0][j] = 0;
                }
            }
        }
        for (int i = 1; i < m; ++i) {
            if (matrix[i][0] == 0) {
                for (int j = 1; j < n; ++j) matrix[i][j] = 0;
            }
        }
        for (int j = 1; j < n; ++j) {
            if (matrix[0][j] == 0) {
                for (int i = 1; i < m; ++i) matrix[i][j] = 0;
            }
        }
        if (row0) {
            for (int j = 0; j < n; ++j) matrix[0][j] = 0;
        }
        if (col0) {
            for (int i = 0; i < m; ++i) matrix[i][0] = 0;
        }
    }
};
// 时间 O(m×n)，空间 O(1)""",
        "pitfalls": """<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 边扫描边立即把整行整列清零：会把后面的真实 <code>0</code> 提前抹掉，漏标应清零的行列。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 忘记单独处理第一行/第一列：直接用 <code>matrix[0][j]</code>、<code>matrix[i][0]</code> 记录首行首列是否该清零，会与标记阶段互相覆盖，必须用 <code>row0</code> / <code>col0</code>。</p>
<p class="pitfall-item"><span class="pitfall-icon">&#x2757;</span> 标记与清零顺序颠倒：须先完成全部「写标记」，再按标记批量清零，最后才处理 <code>row0/col0</code> 对应的首行首列。</p>""",
        "edge_cases": """<div class="edge-case">
    <div class="edge-label">Case 1：单格矩阵</div>
    <code>matrix = [[0]] → [[0]]</code>（<code>row0</code>、<code>col0</code> 均为真，结果仍为 0）
</div>
<div class="edge-case">
    <div class="edge-label">Case 2：无零元素</div>
    <code>matrix = [[1,2],[3,4]] → 不变</code>（标记阶段不写任何 0）
</div>
<div class="edge-case">
    <div class="edge-label">Case 3：首行含零</div>
    <code>matrix = [[0,1,2,0],...] → 首行全 0</code>（官方示例 2，依赖 <code>row0</code>）
</div>
<div class="edge-case">
    <div class="edge-label">Case 4：首列含零</div>
    <code>某行第一列为 0 → 整列清零</code>（依赖 <code>col0</code> 与 <code>matrix[i][0]</code> 标记配合）
</div>
<div class="edge-case">
    <div class="edge-label">Case 5：中心单点零</div>
    <code>[[1,1,1],[1,0,1],[1,1,1]] → 第 2 行第 2 列全 0</code>（官方示例 1）
</div>""",
    },
}


def get_problem_semantics(slug: str) -> Optional[dict]:
    """获取预置的变量语义数据（仅精讲题库中的题目有）"""
    return VAR_SEMANTICS_DATA.get(slug)


_POOL_CACHE: Optional[list] = None


def load_pool() -> list:
    """加载候选题库（LeetCode 前 200 题），跳过会员专享题（免费 API 取不到）。

    返回按题号升序的列表，每项含 id / slug / title_en / difficulty。
    """
    global _POOL_CACHE
    if _POOL_CACHE is not None:
        return _POOL_CACHE
    pool: list = []
    if POOL_FILE.exists():
        with open(POOL_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
        pool = [p for p in raw if not p.get("paid_only")]
        pool.sort(key=lambda p: p.get("id", 0))
    _POOL_CACHE = pool
    return pool


def _pool_slug_to_meta() -> dict:
    return {p["slug"]: p for p in load_pool()}


# 英文/中文难度 → 中文难度
_DIFF_ZH = {
    "Easy": "简单", "Medium": "中等", "Hard": "困难",
    "简单": "简单", "中等": "中等", "困难": "困难",
}
_DIFF_CLASS = {"简单": "easy", "中等": "medium", "困难": "hard"}


def resolve_difficulty(slug: str, html_content: str = None, semantics: dict = None) -> str:
    """解析题目难度（中文）。优先级：显式 semantics → 精讲库 → 候选池 → 归档页 HTML → 默认中等。"""
    if semantics and semantics.get("difficulty"):
        return _DIFF_ZH.get(semantics["difficulty"], "中等")
    data = VAR_SEMANTICS_DATA.get(slug)
    if data and data.get("difficulty"):
        return _DIFF_ZH.get(data["difficulty"], "中等")
    meta = _pool_slug_to_meta().get(slug)
    if meta and meta.get("difficulty"):
        return _DIFF_ZH.get(meta["difficulty"], "中等")
    if html_content:
        m = re.search(r'problem-difficulty[^>]*>\s*(简单|中等|困难)', html_content)
        if m:
            return m.group(1)
    return "中等"


def build_semantics_from_leetcode(slug: str) -> Optional[dict]:
    """题库中没有精讲的题目：实时从 LeetCode 拉取官方中文题面 + 代码片段，
    组装成 render_template / 语音生成可用的字典。

    精讲专属字段（变量语义 / 思考 / 落码步骤 / 坑 / 边界 / 复杂度）留空，
    模板会自动省略这些区块。拉取失败返回 None。
    """
    try:
        from scripts.leetcode_api import fetch_problem_detail
        q = fetch_problem_detail(slug)
    except Exception as e:
        print(f"⚠ 拉取 LeetCode 题目 {slug} 失败: {e}")
        return None
    if not q or not q.get("questionFrontendId"):
        return None

    snippets = {s.get("langSlug"): s.get("code", "") for s in (q.get("codeSnippets") or [])}
    code_python = snippets.get("python3") or snippets.get("python") or ""
    code_cpp = snippets.get("cpp") or ""

    tags = q.get("topicTags") or []
    ptype = (tags[0].get("translatedName") or tags[0].get("name")) if tags else "算法题"

    return {
        "title": q.get("translatedTitle") or q.get("title") or slug,
        "frontend_id": str(q.get("questionFrontendId", "")),
        "type": ptype or "算法题",
        "difficulty": _DIFF_ZH.get(q.get("difficulty", ""), "中等"),
        "time_complexity": "",
        "space_complexity": "",
        # translatedContent 已包含题面 + 示例，整体作为描述展示
        "description": q.get("translatedContent") or "",
        "examples": "",
        "var_semantics": "",
        "thinking_steps": "",
        "code_steps": "",
        "code_python": code_python,
        "code_cpp": code_cpp,
        "pitfalls": "",
        "edge_cases": "",
    }


def _html_escape(text: str) -> str:
    """转义代码中的 < > &，避免 vector<int> 之类被当成 HTML 标签吞掉。"""
    if not text:
        return ""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _frontend_id_to_slug() -> dict[str, str]:
    """题号 → slug 映射（精讲题库 + 候选题池，用于从归档页重建历史）"""
    mapping = {data["frontend_id"]: slug for slug, data in VAR_SEMANTICS_DATA.items()}
    for p in load_pool():
        mapping.setdefault(str(p.get("id", "")), p.get("slug", ""))
    return mapping


def rebuild_history_from_archives() -> list:
    """从 docs/archive/ 已发布页面重建推荐历史（Git 持久化的真实来源）"""
    id_to_slug = _frontend_id_to_slug()
    history = []
    if not ARCHIVE.exists():
        return history

    for path in sorted(ARCHIVE.glob("*.html")):
        date_str = path.stem
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date_str):
            continue
        content = path.read_text(encoding="utf-8")
        match = re.search(r'problem-id">#(\d+)<', content)
        if not match:
            continue
        slug = id_to_slug.get(match.group(1))
        if not slug:
            continue
        semantics = VAR_SEMANTICS_DATA.get(slug)
        if semantics:
            title = semantics.get("title", slug)
            ptype = semantics.get("type", "")
        else:
            # 池内非精讲题：标题从归档页里抓，题型无法确定
            title_match = re.search(r'class="problem-title">([^<]+)<', content)
            title = title_match.group(1).strip() if title_match else slug
            ptype = ""
        history.append({
            "date": date_str,
            "slug": slug,
            "title": title,
            "type": ptype,
            "difficulty": resolve_difficulty(slug, html_content=content, semantics=semantics),
        })
    return history


def load_history() -> list:
    """加载推荐历史，合并 history.json 与 archive 页面（archive 优先）"""
    file_history = []
    path = DATA / "history.json"
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            file_history = json.load(f)

    merged: dict[str, dict] = {}
    for item in file_history:
        merged[item.get("date", "")] = item
    for item in rebuild_history_from_archives():
        prev = merged.get(item["date"], {})
        # archive 重建可能缺 type（非精讲题）；保留文件里已有字段
        if not item.get("type") and prev.get("type"):
            item = {**item, "type": prev["type"]}
        if not item.get("difficulty") and prev.get("difficulty"):
            item = {**item, "difficulty": prev["difficulty"]}
        merged[item["date"]] = item

    result = sorted(merged.values(), key=lambda x: x.get("date", ""))
    for item in result:
        if not item.get("difficulty"):
            item["difficulty"] = resolve_difficulty(item.get("slug", ""))
    return result


def save_history(history: list):
    """保存推荐历史"""
    DATA.mkdir(parents=True, exist_ok=True)
    with open(DATA / "history.json", "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)


def _last_used_map(history: list) -> dict:
    """slug -> 最近一次被推荐的日期"""
    last_used: dict[str, str] = {}
    for item in history:
        s = item.get("slug", "")
        d = item.get("date", "")
        if s and d > last_used.get(s, ""):
            last_used[s] = d
    return last_used


def select_problem(use_api: bool = False, use_bank: bool = True) -> tuple:
    """选择今日推荐的题目。返回 (slug, source) 或 (None, None)。

    候选题库是 LeetCode 前 200 题（data/problem_pool.json）。优先选题号最小的
    未推荐过的题；全部推荐过后，按「最久未推荐」轮换，保证约 200 天内不重复、
    且绝不会连续两天推荐同一道题。
    """
    history = load_history()
    used_slugs = {item.get("slug", "") for item in history}
    pool = load_pool()

    # 策略 1：按题号顺序，从候选题库里选第一道还没推荐过的题
    if use_bank and pool:
        for entry in pool:
            if entry["slug"] not in used_slugs:
                return (entry["slug"], "pool")

    # 策略 2：可选地尝试 LeetCode API（每日一题 / 热门题）
    if use_api:
        try:
            from scripts.leetcode_api import fetch_hot_problems, fetch_daily_problem
            daily = fetch_daily_problem()
            daily_slug = daily.get("titleSlug", "")
            if daily_slug and daily_slug not in used_slugs:
                return (daily_slug, "api-daily")

            hot = fetch_hot_problems(limit=50)
            for p in hot:
                slug = p.get("titleSlug", "")
                if slug and slug not in used_slugs:
                    return (slug, "api-hot")
        except Exception:
            pass

    # 策略 3：候选题库全部推荐过 → 轮换「最久未推荐」的题目
    # （不能永远返回第一题，否则题库用完后每天都推荐同一道题造成重复）
    if use_bank and pool:
        last_used = _last_used_map(history)
        # 按 (最近推荐日期, 题号) 升序取第一个：最久没推荐的排最前，平局按题号。
        best = min(pool, key=lambda e: (last_used.get(e["slug"], ""), e.get("id", 0)))
        return (best["slug"], "pool-cycle")

    # 兜底：候选题库不可用时，回退到精讲题库轮换
    if use_bank and VAR_SEMANTICS_DATA:
        slugs = list(VAR_SEMANTICS_DATA.keys())
        last_used = _last_used_map(history)
        best_idx, best_slug = min(
            enumerate(slugs),
            key=lambda pair: (last_used.get(pair[1], ""), pair[0]),
        )
        return (best_slug, "bank-cycle")

    return (None, None)


def render_template(slug: str, semantics: dict, date_str: str = None, has_audio: bool = False) -> str:
    """将变量语义数据填充到 HTML 模板中"""
    if date_str is None:
        date_str = date.today().isoformat()

    from scripts.generate_audio import render_audio_section, AUDIO_SCRIPT_JS

    template_path = TEMPLATES / "problem.html"
    with open(template_path, "r", encoding="utf-8") as f:
        template = f.read()

    ptype = semantics.get("type", "")
    diff = semantics.get("difficulty", "中等")
    type_class = TYPE_CLASS_MAP.get(ptype, "other")
    diff_class = {
        "简单": "easy", "中等": "medium", "困难": "hard",
        "Easy": "easy", "Medium": "medium", "Hard": "hard",
    }.get(diff, "medium")

    replacements = {
        "{{TITLE}}": semantics.get("title", slug),
        "{{FRONTEND_ID}}": semantics.get("frontend_id", ""),
        "{{SLUG}}": slug,
        "{{DATE}}": date_str,
        "{{PROBLEM_TYPE}}": ptype,
        "{{DIFFICULTY}}": diff,
        "{{TYPE_CLASS}}": type_class,
        "{{DIFFICULTY_CLASS}}": diff_class,
        "{{DESCRIPTION}}": semantics.get("description", ""),
        "{{EXAMPLES}}": semantics.get("examples", ""),
        "{{VAR_SEMANTICS}}": semantics.get("var_semantics", ""),
        "{{THINKING_STEPS}}": semantics.get("thinking_steps", ""),
        "{{CODE_STEPS}}": semantics.get("code_steps", ""),
        "{{CODE_PYTHON}}": _html_escape(semantics.get("code_python", "")),
        "{{CODE_CPP}}": _html_escape(semantics.get("code_cpp", "")),
        "{{TIME_COMPLEXITY}}": semantics.get("time_complexity", ""),
        "{{SPACE_COMPLEXITY}}": semantics.get("space_complexity", ""),
        "{{PITFALLS}}": semantics.get("pitfalls", ""),
        "{{EDGE_CASES}}": semantics.get("edge_cases", ""),
        "{{AUDIO_SECTION}}": render_audio_section(date_str) if has_audio else "",
        "{{AUDIO_SCRIPT}}": AUDIO_SCRIPT_JS if has_audio else "",
    }

    # 省略没有内容的可选区块（自动出页的题目通常只有题面 + 官方代码）
    template = _strip_empty_sections(template, semantics)

    for key, value in replacements.items():
        template = template.replace(key, value)

    return template


# 可选区块标记 → 判断是否为空所依据的 semantics 字段
_OPTIONAL_SECTIONS = {
    "THINKING": ["thinking_steps"],
    "VARSEM": ["var_semantics"],
    "CODESTEPS": ["code_steps"],
    "CODE": ["code_python", "code_cpp"],
    "COMPLEXITY": ["time_complexity", "space_complexity"],
    "PITFALLS": ["pitfalls"],
    "EDGECASES": ["edge_cases"],
}


def _strip_empty_sections(template: str, semantics: dict) -> str:
    """模板中用 <!--S:NAME-->...<!--/S:NAME--> 包裹可选区块；
    若对应字段全为空则整段删除，否则只删掉标记注释。"""
    for name, fields in _OPTIONAL_SECTIONS.items():
        has_content = any((semantics.get(f) or "").strip() for f in fields)
        pattern = re.compile(
            r"[ \t]*<!--S:%s-->.*?<!--/S:%s-->[ \t]*\n?" % (name, name),
            flags=re.S,
        )
        if has_content:
            # 保留内容，去掉标记注释本身
            template = template.replace(f"<!--S:{name}-->", "").replace(f"<!--/S:{name}-->", "")
        else:
            template = pattern.sub("", template)
    return template


def generate_index_html(today_slug: str = None, today_semantics: dict = None,
                        target_date: str = None):
    """生成/更新主页面 index.html"""
    history = load_history()
    featured_date = target_date or date.today().isoformat()

    # 构建归档列表（排除今日推荐，避免重复展示）
    archive_items = []
    for item in history:
        if item.get("date") == featured_date:
            continue
        archive_items.append({
            "date": item.get("date", ""),
            "slug": item.get("slug", ""),
            "title": item.get("title", ""),
            "type": item.get("type", ""),
            "difficulty": resolve_difficulty(
                item.get("slug", ""),
                semantics={"difficulty": item["difficulty"]} if item.get("difficulty") else None,
            ),
        })

    # 构建今日题目卡片
    today_html = ""
    if today_slug and today_semantics:
        ptype = today_semantics.get("type", "")
        type_class = TYPE_CLASS_MAP.get(ptype, "other")
        diff = today_semantics.get("difficulty", "中等")
        diff_class = _DIFF_CLASS.get(diff, "medium")
        from scripts.generate_audio import render_audio_section
        audio_block = render_audio_section(featured_date, base_path="audio")
        today_html = f"""<div class="today-problem">
            <div class="today-label">&#x1F4C5; 今日推荐</div>
            <h2><a href="archive/{featured_date}.html">{today_semantics.get('frontend_id', '')}. {today_semantics.get('title', '')}</a></h2>
            <div class="today-meta">
                <span class="problem-type tag-{type_class}">{ptype}</span>
                <span class="problem-difficulty difficulty-{diff_class}">{diff}</span>
            </div>
            {audio_block}
            <p style="margin-top:12px; color:var(--text-secondary); font-size:0.9rem;">
                {today_semantics.get('description', '')[:200]}...
                <a href="archive/{featured_date}.html">[查看完整讲解]</a>
            </p>
        </div>"""

    # 构建归档网格
    archive_html = ""
    for item in reversed(archive_items):
        ptype = item.get("type", "")
        type_class = TYPE_CLASS_MAP.get(ptype, "other")
        diff = item.get("difficulty", "中等")
        diff_class = _DIFF_CLASS.get(diff, "medium")
        archive_html += f"""<div class="archive-item" data-difficulty="{diff}">
            <a href="archive/{item['date']}.html">
                <div class="archive-date">{item['date']}</div>
                <div class="archive-title">{item['title']}</div>
                <div class="archive-meta">
                    <span class="archive-type problem-type tag-{type_class}">{ptype}</span>
                    <span class="problem-difficulty difficulty-{diff_class}">{diff}</span>
                </div>
            </a>
        </div>"""

    # 构建按题型归类区块：按 history 中的 type 聚合，展示每类题目数量与题目列表
    type_groups: dict = {}
    for item in history:
        tname = item.get("type") or "未分类"
        type_groups.setdefault(tname, []).append(item)

    # 题型按题目数降序、同数量按题型名排序；组内题目按日期倒序（最新在前）
    types_html = ""
    for tname, items in sorted(type_groups.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        tclass = TYPE_CLASS_MAP.get(tname, "other")
        item_html = ""
        for it in reversed(items):
            diff = resolve_difficulty(
                it.get("slug", ""),
                semantics={"difficulty": it["difficulty"]} if it.get("difficulty") else None,
            )
            item_html += (
                f'<li data-difficulty="{diff}">'
                f'<a href="archive/{it["date"]}.html">{it["title"]}</a>'
                f'<span class="type-item-date">{it["date"]}</span></li>'
            )
        types_html += f"""<div class="type-card">
            <div class="type-card-header">
                <span class="problem-type tag-{tclass}">{tname}</span>
                <span class="type-count">{len(items)} 题</span>
            </div>
            <ul class="type-problem-list">
                {item_html}
            </ul>
        </div>"""

    index_html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>每日算法 · 变量语义法</title>
    <link rel="stylesheet" href="style.css">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&family=Noto+Sans+SC:wght@400;500;600;700&display=swap" rel="stylesheet">
</head>
<body>
    <header class="site-header">
        <div class="container">
            <a href="index.html" class="logo">
                <span class="logo-icon">&#x25B3;</span>
            </a>
            <span class="header-date">{featured_date}</span>
        </div>
    </header>

    <main class="container">
        <section class="index-hero">
            <h1>每日一道算法题</h1>
            <p class="subtitle">用变量语义法，把「看懂题」稳定转成「写出代码」</p>
        </section>

        {today_html}

        <section class="archive-section">
            <h2>&#x1F4DA; 往期归档</h2>
            <div class="difficulty-filter" role="group" aria-label="按难度筛选">
                <button type="button" class="filter-btn active" data-filter="全部" onclick="filterByDifficulty('全部')">全部</button>
                <button type="button" class="filter-btn filter-easy" data-filter="简单" onclick="filterByDifficulty('简单')">简单</button>
                <button type="button" class="filter-btn filter-medium" data-filter="中等" onclick="filterByDifficulty('中等')">中等</button>
                <button type="button" class="filter-btn filter-hard" data-filter="困难" onclick="filterByDifficulty('困难')">困难</button>
            </div>
            <div class="archive-grid">
                {archive_html if archive_html else '<p style="color:var(--text-tertiary);">暂无归档，第一道题即将推荐！</p>'}
            </div>
            <p class="filter-empty" id="filter-empty" hidden>该难度暂无题目</p>
        </section>

        <section class="types-section">
            <h2>&#x1F4C2; 按题型归类</h2>
            <div class="types-grid">
                {types_html if types_html else '<p style="color:var(--text-tertiary);">暂无题目。</p>'}
            </div>
        </section>
    </main>

    <footer class="site-footer">
        <div class="container">
            <p>每日算法 &mdash; 用变量语义法，把「看懂题」稳定转成「写出代码」</p>
            <p class="footer-meta">基于 daily-algo 项目 · Cursor Automations 自动生成 · 每天 8:00 AM 更新</p>
        </div>
    </footer>
    <script>
    function setSpeed(dateStr, rate) {{
        var audio = document.getElementById('audio-' + dateStr);
        if (!audio) return;
        audio.playbackRate = rate;
        var wrap = audio.closest('.audio-player-wrap');
        if (!wrap) return;
        wrap.querySelectorAll('.speed-btn').forEach(function(btn) {{
            btn.classList.remove('active');
            if (parseFloat(btn.textContent) === rate) btn.classList.add('active');
        }});
    }}
    function filterByDifficulty(diff) {{
        var visible = 0;
        document.querySelectorAll('.archive-item').forEach(function(el) {{
            var match = (diff === '全部' || el.getAttribute('data-difficulty') === diff);
            el.hidden = !match;
            if (match) visible++;
        }});
        document.querySelectorAll('.difficulty-filter .filter-btn').forEach(function(btn) {{
            btn.classList.toggle('active', btn.getAttribute('data-filter') === diff);
        }});
        var empty = document.getElementById('filter-empty');
        if (empty) empty.hidden = visible > 0 || diff === '全部';
    }}
    </script>
</body>
</html>"""

    ARCHIVE.mkdir(parents=True, exist_ok=True)
    with open(DOCS / "index.html", "w", encoding="utf-8") as f:
        f.write(index_html)


def add_to_history(slug: str, semantics: dict, date_str: str = None, force: bool = False):
    """添加一条推荐记录到历史"""
    if date_str is None:
        date_str = date.today().isoformat()

    history = load_history()

    if any(item.get("date") == date_str for item in history):
        if not force:
            print(f"今日 ({date_str}) 已有记录，跳过")
            return
        history = [item for item in history if item.get("date") != date_str]

    history.append({
        "date": date_str,
        "slug": slug,
        "title": semantics.get("title", slug),
        "type": semantics.get("type", ""),
        "difficulty": resolve_difficulty(slug, semantics=semantics),
    })
    save_history(history)


def generate_today(dry_run: bool = False, use_api: bool = False, use_bank: bool = True,
                   force_slug: str = None, target_date: str = None, force: bool = False,
                   skip_audio: bool = False, allow_auto: bool = False) -> bool:
    """生成今日题目页面。

    方案 A：候选题库是前 200 题，但每天必须输出完整「变量语义法」精讲。
    若选中的题目在 VAR_SEMANTICS_DATA 中没有精讲，默认**不出页**，而是提示
    Agent 先补充精讲（避免静默发布只有题面+代码的不完整页面）。
    仅当显式传入 allow_auto=True 时，才用 LeetCode 官方题面临时占位出页。
    """
    today_date = target_date or date.today().isoformat()

    if force_slug:
        slug = force_slug
        semantics = get_problem_semantics(slug)
        source = "manual"
    else:
        slug, source = select_problem(use_api=use_api, use_bank=use_bank)

    if not slug:
        print("没有可用的题目！题库已用完且 API 不可用。")
        return False

    semantics = get_problem_semantics(slug)
    if not semantics:
        # 缺精讲：先拉 LeetCode 官方素材（供 Agent 撰写精讲参考 / 占位出页用）
        material = build_semantics_from_leetcode(slug)
        if allow_auto and material:
            # 仅在显式允许时才用官方题面临时占位（不含变量语义法精讲）
            semantics = material
            source = f"{source}+leetcode(自动占位/精讲缺失)"
        else:
            fid = material.get("frontend_id", "?") if material else "?"
            title = material.get("title", slug) if material else slug
            diff = material.get("difficulty", "?") if material else "?"
            print(f"⚠ 题目「{title}」(#{fid}, {slug}) 尚无「变量语义法」精讲，已跳过、未出页。")
            print("  【方案 A】请先按 COACH-VAR-SEMANTICS.md 为该题在 scripts/generate.py 的")
            print("  VAR_SEMANTICS_DATA 中补充一条完整精讲（题型/难度/描述/示例/变量语义三句法/")
            print("  模拟思考/落码步骤/Python+C++ 代码/复杂度/常见坑/边界 Case），然后重新运行：")
            print(f"    python3 scripts/generate.py --slug={slug} --date={today_date} --force")
            if material:
                print(f"  参考：难度 {diff}；可用 scripts.leetcode_api.fetch_problem_detail('{slug}') 拉官方题面与代码。")
            print("  （仅在确需临时占位时可加 --allow-auto 生成「官方题面版」，但那样不含精讲。）")
            return False

    print(f"今日题目：{semantics['title']} (#{semantics['frontend_id']})")
    print(f"题型：{semantics['type']}")
    print(f"难度：{semantics['difficulty']}")
    print(f"来源：{source}")

    if dry_run:
        print("\n[Dry-run] 跳过文件写入")
        return True

    # 生成语音讲解
    has_audio = False
    if not skip_audio:
        try:
            from scripts.generate_audio import generate_audio
            has_audio = generate_audio(semantics, today_date)
        except ImportError as e:
            print(f"⚠ 语音模块加载失败，跳过语音生成: {e}")
        except Exception as e:
            print(f"⚠ 语音生成失败: {e}")

    # 生成题目页面
    html = render_template(slug, semantics, today_date, has_audio=has_audio)
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    with open(ARCHIVE / f"{today_date}.html", "w", encoding="utf-8") as f:
        f.write(html)

    # 更新主页（含音频播放器）
    generate_index_html(slug, semantics, target_date=today_date)

    # 记录历史
    add_to_history(slug, semantics, today_date, force=force)

    print(f"✓ 已生成 docs/archive/{today_date}.html")
    print(f"✓ 已更新 docs/index.html")
    return True


# ─── CLI ───
def main():
    parser = ArgumentParser(description="每日算法题网站生成器")
    parser.add_argument("--bank", action="store_true", help="只从本地题库选")
    parser.add_argument("--api", action="store_true", help="尝试从 LeetCode API 选")
    parser.add_argument("--dry-run", action="store_true", help="预览但不写入文件")
    parser.add_argument("--slug", type=str, help="指定题目 slug")
    parser.add_argument("--date", type=str, help="指定日期 YYYY-MM-DD（默认今天）")
    parser.add_argument("--force", action="store_true", help="覆盖已有日期的记录")
    parser.add_argument("--list", action="store_true", help="列出题库中所有题目")
    parser.add_argument("--skip-audio", action="store_true", help="跳过语音讲解生成")
    parser.add_argument("--allow-auto", action="store_true",
                        help="缺精讲时用 LeetCode 官方题面临时占位出页（默认关闭，避免发布不完整页）")
    args = parser.parse_args()

    if args.list:
        pool = load_pool()
        print("=== 候选题库：LeetCode 前 200 题（可选 {} 道，会员题已排除）===".format(len(pool)))
        print("--- 其中已内置精讲的题目（共 {} 道）---".format(len(VAR_SEMANTICS_DATA)))
        for slug, data in VAR_SEMANTICS_DATA.items():
            print(f"  #{data['frontend_id']:>4s} {data['title']:<20s} [{data['type']}] {data['difficulty']}")
        print("--- 其余题目被选中时需由 Agent 先补「变量语义法」精讲再出页（方案 A）---")
        return

    generate_today(
        dry_run=args.dry_run,
        use_api=args.api,
        use_bank=not args.api or args.bank,
        force_slug=args.slug,
        target_date=args.date,
        force=args.force,
        skip_audio=args.skip_audio,
        allow_auto=args.allow_auto,
    )


if __name__ == "__main__":
    main()
