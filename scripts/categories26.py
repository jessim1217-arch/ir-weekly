import re
rules=[
{'国际安全':r'国际安全|威慑|战争|联盟|核技术|核安全|国家安全|军事|\b(wars?|security|military|nuclear|deterrence|alliances?|escalation|armed conflict|defen[cs]e)\b',
'经济安全':r'经济安全|供应链|关键矿产|出口管制|制裁|半导体|sanctions?|economic security|supply chains?|export controls?|derisking',
'国际贸易':r'关税|贸易|\btrade\b|tariffs?|wto\b',
'全球治理':r'全球治理|全球经济治理|多边主义|global governance|multilateralism',
'国际组织':r'国际组织|联合国|国际机构|北约|联合国安理会|世界银行|亚太经合组织|international organi[sz]ations?|united nations|\b(imf|nato|wto|world bank|apec)\b',
'外交政策':r'外交|对华政策|对外政策|foreign policy|diploma(cy|tic)|foreign aid',
'科技治理':r'人工智能|技术变革|半导体|科技治理|技术竞争|科技竞争|科技外交|数字治理|半导体|artificial intelligence|\bAI\b|cyber|semiconductor',
'选举政治':r'electio(ns|n|ral)\b|选举','气候治理':'climate|气候','国际法':'international law|国际法|国际刑事|审判','大国关系':'大国|中美|great power|us.china|u.s..china|sino.american'},
{'经济相互依赖':'interdependen|相互依存|相互依赖','威慑理论':'deterrence theory|威慑理论','权力转移':'power transition|权力转移','现实主义':r'\brealism\b|现实主义','建构主义':'constructivism|建构主义','制度拥挤':'institutional crowding','安全化':r'securiti[sz]ation|泛安全化','多边主义':'multilateralism|多边主义','地位追求':'status seeking|地位追求','集体行动':'collective action|集体行动','委托代理':'principal.agent|委托代理','焦点理论':'focal.point theory','规范退化':'规范退化|norm erosion'},
{'定量分析':'regression|panel data|statistical analys|quantitative|计量分析|回归分析|面板数据|定量分析','案例研究':r'case stud|案例研究|案例分析','比较研究':'comparative analys|比较分析|比较研究','实验研究':r'\bexperiments?\b|实验研究','形式模型':r'game.theoretic|formal model|dynamic model|博弈模型','历史研究':'archival (research|evidence|data)|历史研究','文本分析':'text (analysis|as data)|文本分析|内容分析'}]

rules[0].update({
'金融与投资':r'金融|货币|债务|投资|资本市场|汇率|银行|融资|\b(financial|financ(e|ing)|debt|stock markets?|monetary|bank(s|ing)?|currency|investment(s)?|exchange rates?|capital flows?|equity markets?|credit|bonds?)\b',
'区域一体化':r'一体化|欧盟|东盟|欧洲联盟|区域合作|regional integration|European Union|ASEAN|\bEU\b',
'发展与援助':r'发展援助|发展合作|南南合作|全球南方|对外援助|国际发展|foreign aid|development assistance|Global South|development cooperation',
'冲突与和平':r'冲突|战争|和平|武装|停火|内战|\b(conflicts?|peace|war|wars|ceasefire|rebel(s)?|insurgen(cy|ts)|peacebuilding|peacekeeping)\b',
'政治暴力与恐怖主义':r'恐怖主义|极端主义|政治暴力|恐怖袭击|terroris[mt]|radicali[zs]ation|extremis[mt]|political violence',
'气候与环境':r'能源转型|气候|碳排放|环境治理|气候变化|climate|environmental|green finance|energy transition|carbon emissions?|renewable energy',
'移民与难民':r'移民|难民|难民署|migration|migrants?|refugee|asylum'
})
rules[0].pop('气候治理',None)

rules[0]['前沿科技治理']=rules[0]['科技治理']+r'|人工智能治理|大模型|算法监管|量子|芯片管制|数据主权|数字主权|算力|生成式|深度伪造|网络治理|\b(quantum|advanced chips?|chip controls?|foundation models?|generative ai|frontier technolog\w*|emerging technolog\w*|deepfakes?|digital sovereignty|data governance|algorithmic regulation|artificial intelligence)\b'
rules[0]['军事议题']=r'军事|军队|军演|军费|军备|军控|防务|国防|武装力量|海军|空军|陆军|军方|联演|军力|军售|军工|驻军|空袭|战机|防长|航母|防空|无人机|导弹|舰队|北约|军舰|\b(military|armed forces|armed conflict|defen[sc]e|troops?|naval|navy|armies|army|air force|pentagon|NATO|arms control|arms race|airstrikes?|drones?|missiles?|warships?|joint exercises?|forces deployment)\b'
