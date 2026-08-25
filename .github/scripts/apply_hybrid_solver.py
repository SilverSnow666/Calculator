from pathlib import Path

path = Path('index.html')
text = path.read_text(encoding='utf-8')

def replace_once(old, new, label):
    global text
    if old not in text:
        raise SystemExit(f'missing marker: {label}')
    if text.count(old) != 1:
        raise SystemExit(f'non-unique marker {label}: {text.count(old)}')
    text = text.replace(old, new, 1)

replace_once(
'''            <div class="hint">快速档优先在 3 秒内给出可用结果；深度档使用自定义上限继续优化。并行搜索会用多个不同随机起点同时计算并合并最佳结果，速度更快但会增加 CPU 与耗电，默认关闭。达到时间或节点上限不代表已证明全局最优。</div>''',
'''            <div class="hint">快速档优先在 3 秒内给出可用结果；深度档使用自定义上限继续优化。完整解会继续进入 LNS 局部摧毁-精确修复：暂时移走一小片物品，再用 BigInt 冲突检测对局部做精确回填，以跳出普通单件移动的局部最优。并行搜索会用多个不同随机起点同时计算并合并最佳结果，速度更快但会增加 CPU 与耗电，默认关闭。达到时间或节点上限不代表已证明全局最优。</div>''',
'ui hybrid hint')

replace_once(
'''        <li>同一背包与物品配置下，多次计算会自动保留评价最高的方案；若新结果更差，会提示差距并继续显示此前最佳方案。</li>''',
'''        <li>同一背包与物品配置下，多次计算会自动保留评价最高的方案；若新结果更差，会提示差距并继续显示此前最佳方案。</li>\n        <li>融合求解器会保留原有完整装入优先、BigInt 位掩码、单格延迟分配与字典序评分，并在完整方案上追加 LNS（局部摧毁 + 精确修复）搜索。</li>''',
'help hybrid item')

replace_once(
'''    let assignmentChecks = 0;\n    let lastProgress = started;''',
'''    let assignmentChecks = 0;\n    let lnsCycles = 0;\n    let lnsImprovements = 0;\n    let lastProgress = started;''',
'lns counters')

marker = '''    function compareEvaluations(a,b){ return compareEvaluationObjects(a,b); }\n\n    function multiStartFullPackings(deadline,nodeCap){'''
lns_code = r'''    // LNS（Large Neighborhood Search）：从当前完整最佳布局中摧毁一小片物品，\n    // 固定其余物品，再对被移除物品使用现有 Placement + BigInt mask 做局部精确回填。\n    // 这样既保留本求解器的严格评分口径，又能跳出“单件移动”容易卡住的局部最优。\n    function lnsImproveFromBest(deadline,nodeCap){\n      if(!best.complete || best.placements.length<2) return;\n      currentStage='阶段2：LNS 局部摧毁-精确修复';\n      let failStreak=0;\n\n      function pickDestroyIndices(source,k){\n        const movable=[];\n        for(let i=0;i<source.length;i++){\n          const item=items[source[i].itemIndex];\n          if(item && item.placements && item.placements.length>1) movable.push(i);\n        }\n        if(movable.length<2) return [];\n        k=Math.min(k,movable.length);\n        const anchor=movable[Math.floor(rand()*movable.length)];\n        const chosen=[anchor], chosenSet=new Set(chosen);\n        while(chosen.length<k){\n          let bestIdx=-1,bestScore=-Infinity;\n          for(const idx of movable){\n            if(chosenSet.has(idx)) continue;\n            let touch=0;\n            for(const ci of chosen) if(areAdjacent(source[idx],source[ci])) touch++;\n            // 2/3 倾向摧毁一个连通局部，1/3 保留随机性以覆盖远距离交换。\n            const score=touch*(rand()<0.67?10:1)+rand();\n            if(score>bestScore){ bestScore=score; bestIdx=idx; }\n          }\n          if(bestIdx<0) break;\n          chosen.push(bestIdx); chosenSet.add(bestIdx);\n        }\n        return chosen;\n      }\n\n      while(performance.now()<deadline && nodes<nodeCap && best.complete){\n        lnsCycles++;\n        const source=best.placements.slice();\n        const k=Math.min(5,Math.max(2,2+Math.floor(failStreak/2)));\n        const destroyed=pickDestroyIndices(source,k);\n        if(destroyed.length<2) break;\n        const destroyedSet=new Set(destroyed);\n        const fixed=[];\n        let fixedOccupied=0n;\n        for(let i=0;i<source.length;i++){\n          if(destroyedSet.has(i)) continue;\n          fixed.push(source[i]);\n          fixedOccupied|=source[i].mask;\n        }\n        const removedItems=destroyed.map(i=>items[source[i].itemIndex]).filter(Boolean);\n        const repairNodeEnd=Math.min(nodeCap,nodes+Math.max(700,removedItems.length*1400));\n        const before=best;\n        const repaired=[];\n        const memo=new Set();\n\n        function rec(remaining,occupied){\n          nodes++;\n          if(nodes>=repairNodeEnd || nodes>=nodeCap || performance.now()>=deadline) return;\n          if(remaining.length===0){\n            const evc=evaluateConcrete(fixed.concat(repaired));\n            accept(evc);\n            return;\n          }\n          const memoKey=remaining.map(x=>x.itemIndex).sort((a,b)=>a-b).join(',')+'|'+occupied.toString(36);\n          if(memo.has(memoKey)) return;\n          if(memo.size<5000) memo.add(memoKey);\n\n          // MRV：优先回填当前合法位置最少的物品，局部 DFS 的分支会明显更小。\n          let chosenPos=-1, feasible=null;\n          for(let ri=0;ri<remaining.length;ri++){\n            const item=remaining[ri];\n            const cand=[];\n            for(const template of item.placements){\n              if((template.mask&occupied)!==0n) continue;\n              cand.push(instantiate(template,item,fullGroupByUid.get(String(item.uid)) || null));\n            }\n            if(cand.length===0) return;\n            if(!feasible || cand.length<feasible.length){ chosenPos=ri; feasible=cand; }\n          }\n          const item=remaining[chosenPos];\n          const placedNow=fixed.concat(repaired);\n          feasible.sort((a,b)=>{\n            const ab=useBonus?adjacencyGainFor(a,placedNow).bonus:0;\n            const bb=useBonus?adjacencyGainFor(b,placedNow).bonus:0;\n            if(Math.abs(ab-bb)>EPS) return bb-ab;\n            const ap=priorityGainFor(a,placedNow).weighted;\n            const bp=priorityGainFor(b,placedNow).weighted;\n            if(ap!==bp) return bp-ap;\n            const aa=placedNow.reduce((s,p)=>s+(areAdjacent(a,p)?1:0),0);\n            const ba=placedNow.reduce((s,p)=>s+(areAdjacent(b,p)?1:0),0);\n            return ba-aa || (a.mask<b.mask?-1:1);\n          });\n          const nextRemaining=remaining.slice();\n          nextRemaining.splice(chosenPos,1);\n          for(const p of feasible){\n            repaired.push(p);\n            rec(nextRemaining,occupied|p.mask);\n            repaired.pop();\n            if(nodes>=repairNodeEnd || nodes>=nodeCap || performance.now()>=deadline) break;\n          }\n        }\n\n        rec(removedItems,fixedOccupied);\n        if(compareEvaluationObjects(best,before)>0){\n          lnsImprovements++;\n          failStreak=0;\n        }else{\n          failStreak++;\n        }\n        reportProgress(false,{fullPackingFound:true,lnsCycles,lnsImprovements});\n      }\n    }\n\n    function compareEvaluations(a,b){ return compareEvaluationObjects(a,b); }\n\n    function multiStartFullPackings(deadline,nodeCap){'''
replace_once(marker, lns_code, 'insert lns implementation')

replace_once(
'''        const multiDeadline=Math.min(hardDeadline,performance.now()+Math.max(500,Math.min(5000,timeLimit*0.22)));\n        if(performance.now()<multiDeadline && nodes<nodeLimit) multiStartFullPackings(multiDeadline,Math.min(nodeLimit,nodes+Math.max(5000,Math.floor(nodeLimit*0.25))));\n        if(performance.now()<hardDeadline && nodes<nodeLimit) optimizeFullPackings(hardDeadline,nodeLimit);''',
'''        const multiDeadline=Math.min(hardDeadline,performance.now()+Math.max(500,Math.min(5000,timeLimit*0.22)));\n        if(performance.now()<multiDeadline && nodes<nodeLimit) multiStartFullPackings(multiDeadline,Math.min(nodeLimit,nodes+Math.max(5000,Math.floor(nodeLimit*0.25))));\n        const lnsDeadline=Math.min(hardDeadline,performance.now()+Math.max(400,Math.min(3500,timeLimit*0.14)));\n        if(performance.now()<lnsDeadline && nodes<nodeLimit) lnsImproveFromBest(lnsDeadline,Math.min(nodeLimit,nodes+Math.max(3500,Math.floor(nodeLimit*0.14))));\n        if(performance.now()<hardDeadline && nodes<nodeLimit) optimizeFullPackings(hardDeadline,nodeLimit);''',
'call lns')

replace_once(
'''    self.postMessage({type:'done',best:serializeBest(),nodes,elapsed,stopped,fullPackingAttempted,fullPackingFound,fullSearchCutoff,optimizationCutoff,fallbackCutoff,totalArea,totalBase,totalItems,fullGroupCount:fullGroups.length,detailedGroupCount:partialGroups.length,assignmentStrategy:'multi_cell_first_then_singleton_assignment',singletonDeferredCount:singletonCount,assignmentChecks});''',
'''    self.postMessage({type:'done',best:serializeBest(),nodes,elapsed,stopped,fullPackingAttempted,fullPackingFound,fullSearchCutoff,optimizationCutoff,fallbackCutoff,totalArea,totalBase,totalItems,fullGroupCount:fullGroups.length,detailedGroupCount:partialGroups.length,assignmentStrategy:'multi_cell_first_then_singleton_assignment_plus_lns_exact_repair',singletonDeferredCount:singletonCount,assignmentChecks,lnsCycles,lnsImprovements});''',
'done metadata')

replace_once(
'''      solverMeta:{fullPackingAttempted:meta.fullPackingAttempted,fullPackingFound:meta.fullPackingFound,fullSearchCutoff:meta.fullSearchCutoff,optimizationCutoff:meta.optimizationCutoff,fallbackCutoff:meta.fallbackCutoff,totalArea:meta.totalArea,totalBase:meta.totalBase,totalItems:meta.totalItems,fullGroupCount:meta.fullGroupCount,detailedGroupCount:meta.detailedGroupCount,assignmentStrategy:meta.assignmentStrategy,singletonDeferredCount:meta.singletonDeferredCount,assignmentChecks:meta.assignmentChecks,workerCount}\n''',
'''      solverMeta:{fullPackingAttempted:meta.fullPackingAttempted,fullPackingFound:meta.fullPackingFound,fullSearchCutoff:meta.fullSearchCutoff,optimizationCutoff:meta.optimizationCutoff,fallbackCutoff:meta.fallbackCutoff,totalArea:meta.totalArea,totalBase:meta.totalBase,totalItems:meta.totalItems,fullGroupCount:meta.fullGroupCount,detailedGroupCount:meta.detailedGroupCount,assignmentStrategy:meta.assignmentStrategy,singletonDeferredCount:meta.singletonDeferredCount,assignmentChecks:meta.assignmentChecks,lnsCycles:meta.lnsCycles||0,lnsImprovements:meta.lnsImprovements||0,workerCount}\n''',
'main lns metadata')

replace_once(
'''自动布局策略：多格物品先布局，${solverMeta.singletonDeferredCount ?? 0} 件单格物品延后分配（属性分配检查 ${Number(solverMeta.assignmentChecks||0).toLocaleString('zh-CN')} 次）\\n完整装入：${best.complete?'是':'否'}''',
'''自动布局策略：多格物品先布局，${solverMeta.singletonDeferredCount ?? 0} 件单格物品延后分配（属性分配检查 ${Number(solverMeta.assignmentChecks||0).toLocaleString('zh-CN')} 次）\\nLNS 局部精确修复：${Number(solverMeta.lnsCycles||0).toLocaleString('zh-CN')} 轮，刷新最佳 ${Number(solverMeta.lnsImprovements||0).toLocaleString('zh-CN')} 次\\n完整装入：${best.complete?'是':'否'}''',
'status lns line')

path.write_text(text, encoding='utf-8')
print('hybrid solver patch applied')
