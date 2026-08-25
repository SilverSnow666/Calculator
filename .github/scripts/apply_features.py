from pathlib import Path

path = Path('index.html')
text = path.read_text(encoding='utf-8')


def replace_once(old, new, label):
    global text
    count = text.count(old)
    if count != 1:
        raise SystemExit(f'{label}: expected exactly one match, got {count}')
    text = text.replace(old, new, 1)


replace_once(
    "  .inventory-cell-summary .cell-balance.over{color:#b91c1c}\n",
    "  .inventory-cell-summary .cell-balance.over{color:#b91c1c}\n"
    "  .best-result-notice{margin-top:10px;padding:10px 12px;border:1px solid #dbe3ef;border-radius:10px;background:#f8fafc;color:#475569;font-size:13px;line-height:1.6}\n"
    "  .best-result-notice.good{border-color:#bbf7d0;background:#f0fdf4;color:#166534}\n"
    "  .best-result-notice.warn{border-color:#fed7aa;background:#fff7ed;color:#9a3412}\n"
    "  .best-result-notice.neutral{border-color:#dbeafe;background:#eff6ff;color:#1d4ed8}\n",
    'best result notice css',
)

replace_once(
    '        <button id="renumberBtn">重新编号</button>\n',
    '        <button id="renumberBtn">按格数/品质重新编号</button>\n',
    'renumber button label',
)

replace_once(
    '      <div class="hint">每个条目代表一个实际拥有的物品。三格物品是否“自身因相邻受加成”在这里逐个开关。还可填写“邻接优先级”：1 为最高，数字越小越优先；留空则按默认规则计算。</div>\n',
    '      <div class="hint">每个条目代表一个实际拥有的物品。三格物品是否“自身因相邻受加成”在这里逐个开关。还可填写“邻接优先级”：1 为最高，数字越小越优先；留空则按默认规则计算。重新编号时先按占用格数从小到大排序，同格数再按品质红 ＞ 金 ＞ 紫 ＞ 蓝 ＞ 绿排序。</div>\n',
    'inventory hint',
)

replace_once(
    '            <div class="stat">搜索节点<b id="statNodes">-</b></div>\n          </div>\n          <h3>状态</h3>\n',
    '            <div class="stat">搜索节点<b id="statNodes">-</b></div>\n            <div class="stat">已保留最佳<b id="statBestScore">-</b></div>\n            <div class="stat">本次计算<b id="statRunScore">-</b></div>\n          </div>\n          <div id="bestResultNotice" class="best-result-notice neutral">尚无已保留的最佳方案。完成一次计算后会自动保留同一配置下评价最高的方案。</div>\n          <h3>状态</h3>\n',
    'best result UI',
)

replace_once(
    "const QUALITY_MAP = Object.fromEntries(QUALITY_OPTIONS.map(q=>[q.id,q]));\n",
    "const QUALITY_MAP = Object.fromEntries(QUALITY_OPTIONS.map(q=>[q.id,q]));\nconst QUALITY_SORT_RANK = {red:5, gold:4, purple:3, blue:2, green:1};\n",
    'quality sort rank',
)

replace_once(
    'let lastResult = null;\n',
    "let lastResult = null;\nlet retainedBestRecord = null;\nconst RETAINED_BEST_STORAGE_KEY = 'bagSolverRetainedBestV1';\n",
    'retained best globals',
)

replace_once(
    "function renumberInventory(){\n  inventory.forEach((it, idx)=>{ it.no = idx + 1; });\n  nextItemNo = inventory.length + 1;\n  renderInventoryTable();\n  renderResultGrid(null);\n  lastResult = null;\n}\n",
    "function renumberInventory(){\n  inventory = inventory\n    .map((item, originalIndex)=>({item, originalIndex}))\n    .sort((a,b)=>{\n      const areaA = Array.isArray(a.item.cells) ? a.item.cells.length : 0;\n      const areaB = Array.isArray(b.item.cells) ? b.item.cells.length : 0;\n      if(areaA !== areaB) return areaA - areaB;\n      const qualityA = QUALITY_SORT_RANK[a.item.quality] || 0;\n      const qualityB = QUALITY_SORT_RANK[b.item.quality] || 0;\n      if(qualityA !== qualityB) return qualityB - qualityA;\n      return a.originalIndex - b.originalIndex;\n    })\n    .map(entry=>entry.item);\n  inventory.forEach((it, idx)=>{ it.no = idx + 1; });\n  nextItemNo = inventory.length + 1;\n  renderInventoryTable();\n  renderResultGrid(null);\n  lastResult = null;\n}\n",
    'renumber sorting logic',
)

helper_code = r'''function buildProblemSignature(){
  return JSON.stringify({
    version:1,
    W,H,active,
    allowRotate:document.getElementById('allowRotate').checked,
    allowMirror:document.getElementById('allowMirror').checked,
    useAdjacencyBonus:document.getElementById('useAdjacencyBonus').checked,
    inventory:inventory.map(item=>({
      uid:String(item.uid ?? ''),
      no:Number(item.no) || 0,
      typeId:String(item.typeId ?? ''),
      name:String(item.name ?? ''),
      cells:normalizeCells(item.cells || []),
      quality:item.quality || 'green',
      value:Number(item.value) || 0,
      bonusRate:Number(item.bonusRate) || 0,
      threeSelfBonus:!!item.threeSelfBonus,
      customPriority:item.customPriority === null || item.customPriority === undefined ? null : Number(item.customPriority)
    }))
  });
}

function getRetainedBestRecord(signature){
  if(retainedBestRecord && retainedBestRecord.signature === signature && retainedBestRecord.result?.best) return retainedBestRecord;
  try{
    const raw = localStorage.getItem(RETAINED_BEST_STORAGE_KEY);
    if(!raw) return null;
    const parsed = JSON.parse(raw);
    if(parsed?.signature !== signature || !parsed?.result?.best) return null;
    retainedBestRecord = parsed;
    return parsed;
  }catch(error){
    console.warn('读取已保留最佳方案失败：', error);
    return null;
  }
}

function saveRetainedBestRecord(record){
  retainedBestRecord = record;
  try{
    localStorage.setItem(RETAINED_BEST_STORAGE_KEY, JSON.stringify(record));
  }catch(error){
    console.warn('保存最佳方案到浏览器本地存储失败：', error);
  }
}

function compareNoticeVectors(a=[],b=[]){
  const n=Math.max(a.length,b.length);
  for(let i=0;i<n;i++){
    const av=Number(a[i])||0, bv=Number(b[i])||0;
    if(av!==bv) return av>bv?1:-1;
  }
  return 0;
}

function describeSolutionDifference(current, previous){
  if(!previous) return '这是当前配置的第一份保留方案。';
  if(!!current.complete !== !!previous.complete){
    return current.complete ? '本次实现了完整装入，因此按现有比较规则明显优于此前未完整装入方案。' : '本次未完整装入，而此前方案可以完整装入，因此此前方案更优。';
  }
  const currentScore=Number(current.totalScore)||0;
  const previousScore=Number(previous.totalScore)||0;
  const delta=currentScore-previousScore;
  if(Math.abs(delta)>1e-9){
    const percent=Math.abs(previousScore)>1e-9 ? `（${delta>0?'+':''}${(delta/Math.abs(previousScore)*100).toFixed(2)}%）` : '';
    return `实际总属性${delta>0?'提高':'降低'} ${formatNum(Math.abs(delta))}${percent}。`;
  }
  const manualCmp=compareNoticeVectors(current.manualPriorityVector,previous.manualPriorityVector);
  if(manualCmp!==0) return `实际总属性相同，但本次手动邻接优先级结果${manualCmp>0?'更好':'更差'}。`;
  const defaultCmp=compareNoticeVectors(current.defaultPriorityVector,previous.defaultPriorityVector);
  if(defaultCmp!==0) return `实际总属性相同，但本次默认重点物品邻接结果${defaultCmp>0?'更好':'更差'}。`;
  const adjacencyDelta=(Number(current.adjacencyCount)||0)-(Number(previous.adjacencyCount)||0);
  if(adjacencyDelta!==0) return `前述指标相同，本次总邻接数量${adjacencyDelta>0?'更多':'更少'} ${Math.abs(adjacencyDelta)} 对。`;
  return '两次方案按当前全部比较规则评价持平。';
}

function showRetainedBestSearchState(retainedBest){
  const bestStat=document.getElementById('statBestScore');
  const runStat=document.getElementById('statRunScore');
  const notice=document.getElementById('bestResultNotice');
  if(runStat) runStat.textContent='计算中';
  if(bestStat) bestStat.textContent=retainedBest ? formatNum(retainedBest.totalScore) : '-';
  if(!notice) return;
  notice.className='best-result-notice neutral';
  notice.textContent=retainedBest
    ? `已载入同一配置下此前保留的最佳方案（实际总属性 ${formatNum(retainedBest.totalScore)}）。本次搜索只有找到更优方案才会替换它。`
    : '当前配置还没有保留方案。本次计算结束后会自动保存评价最高的结果。';
}

function renderBestResultNotice(currentBest, previousBest, comparisonToPrevious, retainedBest){
  const bestStat=document.getElementById('statBestScore');
  const runStat=document.getElementById('statRunScore');
  const notice=document.getElementById('bestResultNotice');
  if(bestStat) bestStat.textContent=retainedBest ? formatNum(retainedBest.totalScore) : '-';
  if(runStat) runStat.textContent=currentBest ? formatNum(currentBest.totalScore) : '-';
  if(!notice || !currentBest) return;
  const detail=describeSolutionDifference(currentBest, previousBest);
  if(!previousBest){
    notice.className='best-result-notice good';
    notice.textContent=`已建立当前配置的首个最佳方案：实际总属性 ${formatNum(currentBest.totalScore)}。${detail}`;
  }else if(comparisonToPrevious>0){
    notice.className='best-result-notice good';
    notice.textContent=`本次方案优于此前最佳，已刷新保留方案。${detail}`;
  }else if(comparisonToPrevious<0){
    notice.className='best-result-notice warn';
    notice.textContent=`本次方案低于已保留最佳，未覆盖原方案；界面继续显示最佳方案。${detail}`;
  }else{
    notice.className='best-result-notice neutral';
    notice.textContent=`本次方案与已保留最佳持平，继续保留原方案。${detail}`;
  }
}
'''

replace_once(
    '\nfunction solveAndRender(){\n',
    '\n' + helper_code + '\nfunction solveAndRender(){\n',
    'retained best helpers',
)

replace_once(
    "  const workerCount=parallel?Math.max(2,Math.min(workerLimit,Math.floor(Number(document.getElementById('workerCount').value)||2))):1;\n\n  const serialItems = items.map(t=>({\n",
    "  const workerCount=parallel?Math.max(2,Math.min(workerLimit,Math.floor(Number(document.getElementById('workerCount').value)||2))):1;\n  const problemSignature = buildProblemSignature();\n  const retainedBeforeRun = getRetainedBestRecord(problemSignature);\n  const retainedBeforeBest = retainedBeforeRun?.result?.best || null;\n  if(retainedBeforeBest) renderResultGrid(retainedBeforeBest);\n  showRetainedBestSearchState(retainedBeforeBest);\n\n  const serialItems = items.map(t=>({\n",
    'solve retained setup',
)

replace_once(
    "    const best=globalBest, meta=winningMessage;\n    lastResult = {\n",
    "    const best=globalBest, meta=winningMessage;\n    const currentResult = {\n",
    'current result variable',
)

replace_once(
    "    };\n    solverWorkers=[]; solverWorker=null; stopSolverStatusHeartbeat(); setSolverRunning(false);\n    renderResultGrid(best);\n    renderStats(best,totalNodes,lastResult.elapsed,meta.stopped,activeCells,skipped,lastResult.solverMeta);\n  };\n",
    "    };\n    const previousRecord=getRetainedBestRecord(problemSignature);\n    const previousBest=previousRecord?.result?.best || null;\n    const comparisonToPrevious=previousBest ? compareSolverBest(best,previousBest) : 1;\n    let retainedRecord=previousRecord;\n    if(!previousBest || comparisonToPrevious>0){\n      retainedRecord={signature:problemSignature,result:currentResult,savedAt:Date.now()};\n      saveRetainedBestRecord(retainedRecord);\n    }\n    const retainedResult=retainedRecord?.result || currentResult;\n    lastResult=retainedResult;\n    solverWorkers=[]; solverWorker=null; stopSolverStatusHeartbeat(); setSolverRunning(false);\n    renderResultGrid(lastResult.best);\n    renderStats(lastResult.best,lastResult.nodes,lastResult.elapsed,lastResult.stopped,activeCells,lastResult.skipped || skipped,lastResult.solverMeta);\n    renderBestResultNotice(best,previousBest,comparisonToPrevious,lastResult.best);\n  };\n",
    'finish retention logic',
)

replace_once(
    "    if(msg.type === 'incumbent'){\n      if(compareSolverBest(msg.best,globalBest)>0){ globalBest=msg.best; renderResultGrid(msg.best); }\n",
    "    if(msg.type === 'incumbent'){\n      if(compareSolverBest(msg.best,globalBest)>0){\n        globalBest=msg.best;\n        const displayBest=retainedBeforeBest && compareSolverBest(retainedBeforeBest,msg.best)>=0 ? retainedBeforeBest : msg.best;\n        renderResultGrid(displayBest);\n      }\n",
    'incumbent retained display',
)

replace_once(
    '        <li>开启“自身受加成”的红色三格物品按自身邻接规则计算；未开启的三格物品不因相邻物品给自身加成。</li>\n',
    '        <li>开启“自身受加成”的红色三格物品按自身邻接规则计算；未开启的三格物品不因相邻物品给自身加成。</li>\n        <li>同一背包与物品配置下，多次计算会自动保留评价最高的方案；若新结果更差，会提示差距并继续显示此前最佳方案。</li>\n',
    'help retained best',
)

path.write_text(text, encoding='utf-8')
print('index.html patched successfully')
