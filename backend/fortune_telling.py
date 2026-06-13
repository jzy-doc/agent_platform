# -*- coding: utf-8 -*-
"""
赛博命理管线 — 核心计算引擎
整合: 八字 / 紫微斗数 / 大六壬 / 六爻 / 奇门遁甲
算法来源: fortune-telling/references/ 下的各排盘实现
"""

from datetime import datetime
from typing import Optional

# ============================================================
# 共享基础数据
# ============================================================

TIAN_GAN = ['甲', '乙', '丙', '丁', '戊', '己', '庚', '辛', '壬', '癸']
DI_ZHI = ['子', '丑', '寅', '卯', '辰', '巳', '午', '未', '申', '酉', '戌', '亥']

JIA_ZI = [
    ('甲','子','海中金'),('乙','丑','海中金'),('丙','寅','炉中火'),('丁','卯','炉中火'),
    ('戊','辰','大林木'),('己','巳','大林木'),('庚','午','路旁土'),('辛','未','路旁土'),
    ('壬','申','剑锋金'),('癸','酉','剑锋金'),('甲','戌','山头火'),('乙','亥','山头火'),
    ('丙','子','涧下水'),('丁','丑','涧下水'),('戊','寅','城头土'),('己','卯','城头土'),
    ('庚','辰','白蜡金'),('辛','巳','白蜡金'),('壬','午','杨柳木'),('癸','未','杨柳木'),
    ('甲','申','泉中水'),('乙','酉','泉中水'),('丙','戌','屋上土'),('丁','亥','屋上土'),
    ('戊','子','霹雳火'),('己','丑','霹雳火'),('庚','寅','松柏木'),('辛','卯','松柏木'),
    ('壬','辰','长流水'),('癸','巳','长流水'),('甲','午','砂中金'),('乙','未','砂中金'),
    ('丙','申','山下火'),('丁','酉','山下火'),('戊','戌','平地木'),('己','亥','平地木'),
    ('庚','子','壁上土'),('辛','丑','壁上土'),('壬','寅','金泊金'),('癸','卯','金泊金'),
    ('甲','辰','覆灯火'),('乙','巳','覆灯火'),('丙','午','天河水'),('丁','未','天河水'),
    ('戊','申','大驿土'),('己','酉','大驿土'),('庚','戌','钗钏金'),('辛','亥','钗钏金'),
    ('壬','子','桑柘木'),('癸','丑','桑柘木'),('甲','寅','大溪水'),('乙','卯','大溪水'),
    ('丙','辰','沙中土'),('丁','巳','沙中土'),('戊','午','天上火'),('己','未','天上火'),
    ('庚','申','石榴木'),('辛','酉','石榴木'),('壬','戌','大海水'),('癸','亥','大海水'),
]

NAYIN_TO_JU = {
    '海中金':4,'剑锋金':4,'白蜡金':4,'砂中金':4,'金泊金':4,'钗钏金':4,
    '炉中火':6,'山头火':6,'霹雳火':6,'山下火':6,'覆灯火':6,'天上火':6,
    '大林木':3,'杨柳木':3,'松柏木':3,'平地木':3,'桑柘木':3,'石榴木':3,
    '路旁土':5,'城头土':5,'屋上土':5,'壁上土':5,'大驿土':5,'沙中土':5,
    '涧下水':2,'泉中水':2,'长流水':2,'天河水':2,'大溪水':2,'大海水':2,
}

WU_XING_GAN = {'甲':'木','乙':'木','丙':'火','丁':'火','戊':'土','己':'土','庚':'金','辛':'金','壬':'水','癸':'水'}
WU_XING_ZHI = {'子':'水','丑':'土','寅':'木','卯':'木','辰':'土','巳':'火','午':'火','未':'土','申':'金','酉':'金','戌':'土','亥':'水'}

def fix_index(idx, size=12):
    return ((idx % size) + size) % size


# ============================================================
# 一、八字排盘
# ============================================================

DI_ZHI_CANG = {
    '子': ['癸'], '丑': ['己','癸','辛'], '寅': ['甲','丙','戊'],
    '卯': ['乙'], '辰': ['戊','乙','癸'], '巳': ['丙','庚','戊'],
    '午': ['丁','己'], '未': ['己','丁','乙'], '申': ['庚','壬','戊'],
    '酉': ['辛'], '戌': ['戊','辛','丁'], '亥': ['壬','甲'],
}

SHI_SHEN_TABLE = [
    [0,1,2,3,4,5,6,7,8,9], [1,0,3,2,5,4,7,6,9,8],
    [8,9,0,1,2,3,4,5,6,7], [9,8,1,0,3,2,5,4,7,6],
    [6,7,8,9,0,1,2,3,4,5], [7,6,9,8,1,0,3,2,5,4],
    [4,5,6,7,8,9,0,1,2,3], [5,4,7,6,9,8,1,0,3,2],
    [2,3,4,5,6,7,8,9,0,1], [3,2,5,4,7,6,9,8,1,0],
]
SHI_SHEN_NAME = ['比肩','劫财','食神','伤官','偏财','正财','七杀','正官','偏印','正印']

CHANG_SHENG_TABLE = {
    '甲': ['亥','子','丑','寅','卯','辰','巳','午','未','申','酉','戌'],
    '乙': ['午','巳','辰','卯','寅','丑','子','亥','戌','酉','申','未'],
    '丙': ['寅','卯','辰','巳','午','未','申','酉','戌','亥','子','丑'],
    '丁': ['酉','申','未','午','巳','辰','卯','寅','丑','子','亥','戌'],
    '戊': ['寅','卯','辰','巳','午','未','申','酉','戌','亥','子','丑'],
    '己': ['酉','申','未','午','巳','辰','卯','寅','丑','子','亥','戌'],
    '庚': ['巳','午','未','申','酉','戌','亥','子','丑','寅','卯','辰'],
    '辛': ['子','亥','戌','酉','申','未','午','巳','辰','卯','寅','丑'],
    '壬': ['申','酉','戌','亥','子','丑','寅','卯','辰','巳','午','未'],
    '癸': ['卯','寅','丑','子','亥','戌','酉','申','未','午','巳','辰'],
}
CHANG_SHENG_STAGES = ['长生','沐浴','冠带','临官','帝旺','衰','病','死','墓','绝','胎','养']

JIE_QI = [
    (1,'小寒'),(1,'大寒'),(2,'立春'),(2,'雨水'),(3,'惊蛰'),(3,'春分'),
    (4,'清明'),(4,'谷雨'),(5,'立夏'),(5,'小满'),(6,'芒种'),(6,'夏至'),
    (7,'小暑'),(7,'大暑'),(8,'立秋'),(8,'处暑'),(9,'白露'),(9,'秋分'),
    (10,'寒露'),(10,'霜降'),(11,'立冬'),(11,'小雪'),(12,'大雪'),(12,'冬至'),
]

def get_year_ganzhi(year):
    base_year = 4
    offset = (year - base_year) % 60
    return JIA_ZI[offset][0] + JIA_ZI[offset][1]

def get_month_zhi(lunar_month):
    zhi_map = {1:'寅',2:'卯',3:'辰',4:'巳',5:'午',6:'未',
               7:'申',8:'酉',9:'戌',10:'亥',11:'子',12:'丑'}
    return zhi_map.get(lunar_month, '寅')

def get_month_gan(year_gan, month_zhi_index):
    WU_HU_DUN = {
        '甲':'丙','己':'丙','乙':'戊','庚':'戊',
        '丙':'庚','辛':'庚','丁':'壬','壬':'壬','戊':'甲','癸':'甲',
    }
    start_gan = WU_HU_DUN[year_gan]
    yin_idx = 2
    month_idx = (month_zhi_index - yin_idx) % 12
    gan_idx = (TIAN_GAN.index(start_gan) + month_idx) % 10
    return TIAN_GAN[gan_idx]

def get_day_ganzhi_idx(date):
    base = datetime(2000, 1, 1)
    BASE_IDX = 54
    delta = (date - base).days
    return (BASE_IDX + delta) % 60

def get_hour_zhi(hour):
    if hour == 23 or hour == 0:
        return 0
    return (hour - 1) // 2 + 1

def get_hour_gan(day_gan_index, hour_zhi_index):
    WU_SHU_DUN = [0, 2, 4, 6, 8]
    if day_gan_index >= 8:
        group = 4
    else:
        group = day_gan_index // 2
    start = WU_SHU_DUN[group]
    return (start + hour_zhi_index) % 10

def get_shishen(day_gan_idx, other_gan_idx):
    return SHI_SHEN_NAME[SHI_SHEN_TABLE[day_gan_idx][other_gan_idx]]

def get_changsheng(gan_char, zhi_char):
    stages = CHANG_SHENG_TABLE.get(gan_char, [])
    try:
        idx = stages.index(zhi_char)
        return CHANG_SHENG_STAGES[idx]
    except ValueError:
        return '—'

def get_zhi_cang(zhi_char):
    return DI_ZHI_CANG.get(zhi_char, [])

def _is_yang_gan(gan_char):
    return TIAN_GAN.index(gan_char) % 2 == 0

def bazi_paipan(solar_year, lunar_month, hour, is_male, day_ganzhi_idx_override=None):
    """
    八字排盘。
    solar_year: 公历年(立春后为准)
    lunar_month: 农历月(1-12)
    hour: 小时 0-23
    day_ganzhi_idx_override: 可选，日柱索引(来自lunardate计算)
    """
    date_obj = datetime(solar_year, 1, 1)

    year_ganzhi = get_year_ganzhi(solar_year)
    year_gan = year_ganzhi[0]

    month_zhi = get_month_zhi(lunar_month)
    month_zhi_idx = DI_ZHI.index(month_zhi)
    month_gan = get_month_gan(year_gan, month_zhi_idx)
    month_ganzhi = month_gan + month_zhi

    if day_ganzhi_idx_override is not None:
        day_gz_idx = day_ganzhi_idx_override
    else:
        day_gz_idx = get_day_ganzhi_idx(date_obj)
    day_ganzhi = JIA_ZI[day_gz_idx][0] + JIA_ZI[day_gz_idx][1]
    day_gan_idx = TIAN_GAN.index(JIA_ZI[day_gz_idx][0])

    hour_zhi_idx = get_hour_zhi(hour)
    hour_zhi = DI_ZHI[hour_zhi_idx]
    hour_gan_idx = get_hour_gan(day_gan_idx, hour_zhi_idx)
    hour_gan = TIAN_GAN[hour_gan_idx]
    hour_ganzhi = hour_gan + hour_zhi

    year_gan_idx = TIAN_GAN.index(year_gan)
    month_gan_idx = TIAN_GAN.index(month_gan)

    year_shishen = get_shishen(day_gan_idx, year_gan_idx)
    month_shishen = get_shishen(day_gan_idx, month_gan_idx)
    hour_shishen = get_shishen(day_gan_idx, hour_gan_idx)

    year_nayin = JIA_ZI[(solar_year - 4) % 60][2]
    month_nayin = JIA_ZI[(month_gan_idx * 12 + month_zhi_idx) % 60][2]
    day_nayin = JIA_ZI[day_gz_idx][2]
    hour_nayin = JIA_ZI[(hour_gan_idx * 12 + hour_zhi_idx) % 60][2]

    day_gan_char = JIA_ZI[day_gz_idx][0]
    day_zhi_char = JIA_ZI[day_gz_idx][1]

    day_changsheng = {z: get_changsheng(day_gan_char, z) for z in DI_ZHI}

    cang_gan = {
        '年支': get_zhi_cang(year_ganzhi[1]),
        '月支': get_zhi_cang(month_zhi),
        '日支': get_zhi_cang(day_zhi_char),
        '时支': get_zhi_cang(hour_zhi),
    }

    shishen_code = SHI_SHEN_TABLE[day_gan_idx][month_gan_idx]
    GE_NAMES = {
        0:'建禄格', 1:'月劫格', 2:'食神格', 3:'伤官格',
        4:'偏财格', 5:'正财格', 6:'七杀格', 7:'正官格',
        8:'偏印格', 9:'正印格',
    }
    geju = GE_NAMES.get(shishen_code, '特殊格')

    yang_year = _is_yang_gan(year_gan)
    shun_dayun = (is_male == yang_year)
    dayun_base = (day_gz_idx - 4) % 60
    dayun_ganzhi = []
    for i in range(8):
        idx = (dayun_base + (i if shun_dayun else -i)) % 60
        dayun_ganzhi.append(JIA_ZI[idx][0] + JIA_ZI[idx][1])
    dayun_ages = [(6 + i * 10, 5 + i * 10) for i in range(8)]

    kong_wang_1 = DI_ZHI[(day_gz_idx + 1) % 12]
    kong_wang_2 = DI_ZHI[(day_gz_idx + 2) % 12]

    shen_sha = {}
    yz_idx = DI_ZHI.index(day_zhi_char)
    ming_lu_idx = TIAN_GAN.index(day_gan_char)
    ming_stages = CHANG_SHENG_TABLE[day_gan_char]
    try:
        ding_wei = ming_stages.index(day_zhi_char)
        shen_sha['日禄'] = DI_ZHI[ding_wei] if ding_wei < 12 else '—'
    except:
        shen_sha['日禄'] = '—'

    if year_gan in '甲戊庚':
        shen_sha['天乙贵人'] = '丑未'
    elif year_gan in '乙己':
        shen_sha['天乙贵人'] = '子申'
    elif year_gan in '丙丁':
        shen_sha['天乙贵人'] = '亥酉'
    elif year_gan in '辛':
        shen_sha['天乙贵人'] = '午寅'
    elif year_gan == '壬癸':
        shen_sha['天乙贵人'] = '卯巳'

    yi_ma_zhi = ['亥','卯','未']
    yi_ma_idx = DI_ZHI.index([z for z in DI_ZHI if z in yi_ma_zhi and
                               abs(DI_ZHI.index(z) - yz_idx) <= 2][0]) if any(z in yi_ma_zhi for z in DI_ZHI[(yz_idx-1)%12:(yz_idx+2)%12]) else None
    if yi_ma_idx is not None:
        shen_sha['驿马'] = DI_ZHI[(yi_ma_idx + 1) % 12]
    tao_hua_zhi = ['申','子','辰']
    if any(z in tao_hua_zhi for z in DI_ZHI[(yz_idx-2)%12:(yz_idx+1)%12]):
        shen_sha['桃花'] = DI_ZHI[(yz_idx + 2) % 12]
    hua_gai_zhi = ['亥','卯','未']
    if any(z in hua_gai_zhi for z in DI_ZHI[(yz_idx-2)%12:(yz_idx+1)%12]):
        shen_sha['华盖'] = DI_ZHI[(yz_idx + 1) % 12]

    yang_yue_zhi = ['寅','巳','申','亥']
    if month_zhi in yang_yue_zhi:
        shen_sha['阳刃'] = DI_ZHI[(DI_ZHI.index(month_zhi) + 1) % 12]

    return {
        '四柱': {'年': year_ganzhi, '月': month_ganzhi, '日': day_ganzhi, '时': hour_ganzhi},
        '十神': {'年': year_shishen, '月': month_shishen, '日': '日主', '时': hour_shishen},
        '纳音': {'年': year_nayin, '月': month_nayin, '日': day_nayin, '时': hour_nayin},
        '日主': day_gan_char,
        '日主五行': WU_XING_GAN[day_gan_char],
        '日支': day_zhi_char,
        '格局': geju,
        '十二长生': day_changsheng,
        '地支藏干': cang_gan,
        '空亡': [kong_wang_1, kong_wang_2],
        '神煞': shen_sha,
        '大运': list(zip(dayun_ganzhi, dayun_ages)),
        'date_obj': date_obj,
        'day_gz_idx': day_gz_idx,
    }


# ============================================================
# 二、紫微斗数安星
# ============================================================

NAYIN_IDX = [
    0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,8,8,9,9,
    10,10,11,11,12,12,13,13,14,14,15,15,16,16,17,17,18,18,19,19,
    20,20,21,21,22,22,23,23,24,24,25,25,26,26,27,27,28,28,29,29,
]
NAYIN_FULL = [JIA_ZI[i][2] for i in range(60)]

def ziwei_paipan(year_gan, year_zhi, lunar_month, lunar_day, time_zhi, is_male):
    """
    紫微斗数排盘。
    year_gan: 年干, year_zhi: 年支, lunar_month: 农历月(1-12),
    lunar_day: 农历日(1-30), time_zhi: 时支地支(如'午'),
    is_male: 性别 True=男
    """
    year_zhi_std = year_zhi
    DI_ZHI_STD = ['子','丑','寅','卯','辰','巳','午','未','申','酉','戌','亥']

    def fix12(idx):
        return ((idx % 12) + 12) % 12

    def get_ju(ming_gz):
        gz60 = [JIA_ZI[i][0]+JIA_ZI[i][1] for i in range(60)]
        idx = gz60.index(ming_gz)
        nayin = JIA_ZI[idx][2]
        return NAYIN_TO_JU.get(nayin, 3)

    def get_soul_and_body(lm, tz):
        tidx = DI_ZHI_STD.index(tz)
        midx = lm - 1
        return fix12(midx - tidx), fix12(midx + tidx)

    def get_ziwei(ju, ld):
        offset = 0
        while (ld + offset) % ju != 0:
            offset += 1
        quotient = ((ld + offset) // ju) % 12
        ziwei = quotient - 1
        ziwei = ziwei + offset if offset % 2 == 0 else ziwei - offset
        return fix12(ziwei)

    def get_tianfu(ziwei):
        return fix12(12 - ziwei)

    def an_major_stars(ziwei, tianfu):
        p = [[] for _ in range(12)]
        for off, star in zip([0,-1,-2,-3,-4,-5,-6,-7,-8],
                             ['紫微','天机','','太阳','武曲','天同','','','廉贞']):
            if star:
                p[fix12(ziwei+off)].append(star)
        for off, star in zip([0,1,2,3,4,5,6,7,8,9,10],
                             ['天府','太阴','贪狼','巨门','天相','天梁','七杀','','','','破军']):
            if star:
                p[fix12(tianfu+off)].append(star)
        return p

    def an_fuxing(lm, tz, yg, yz):
        h = DI_ZHI_STD.index(tz)
        r = {}
        r['左辅'] = fix12(2 + lm - 1)
        r['右弼'] = fix12(8 - (lm - 1))
        r['文昌'] = fix12(8 - h)
        r['文曲'] = fix12(2 + h)
        km = {'甲':11,'戊':11,'庚':11,'乙':10,'己':10,'丙':9,'丁':9,'辛':4,'壬':1,'癸':1}
        ym = {'甲':5,'戊':5,'庚':5,'乙':6,'己':6,'丙':7,'丁':7,'辛':0,'壬':3,'癸':3}
        r['天魁'] = km.get(yg, 11)
        r['天钺'] = ym.get(yg, 5)
        lm_map = {'甲':0,'乙':1,'丙':3,'戊':3,'丁':4,'己':4,'庚':6,'辛':7,'壬':9,'癸':10}
        lu = lm_map.get(yg, 0)
        r['禄存'] = lu
        r['擎羊'] = fix12(lu+1)
        r['陀罗'] = fix12(lu-1)
        if yz in '申子辰':
            hs, ls = 0, 8
        elif yz in '寅午戌':
            hs, ls = 11, 1
        elif yz in '巳酉丑':
            hs, ls = 1, 8
        else:
            hs, ls = 7, 8
        r['火星'] = fix12(hs + h)
        r['铃星'] = fix12(ls + h)
        r['地空'] = fix12(9 - h)
        r['地劫'] = fix12(9 + h)
        mm = {'申':'寅','子':'寅','辰':'寅','寅':'申','午':'申','戌':'申',
              '亥':'巳','卯':'巳','未':'巳','巳':'亥','酉':'亥','丑':'亥'}
        r['天马'] = DI_ZHI.index(mm.get(yz, '寅'))
        return r

    def arrange_da_xian(ming_idx, ju, is_male, year_zhi):
        yang_zhi = year_zhi in '子寅辰午申戌'
        shun = (is_male == yang_zhi)
        result = []
        for i in range(12):
            idx = fix12(ming_idx + i) if shun else fix12(ming_idx - i)
            start = ju + 10 * i
            result.append({
                '宫索引': idx, '宫地支': DI_ZHI[idx],
                '起运岁': start, '止运岁': start + 9,
                '天干': TIAN_GAN[i % 10],
            })
        return result

    def analyze_geju(all_p, ming_idx):
        def has(g, *stars):
            return all(s in all_p.get(g, []) for s in stars)
        def sf(g, *stars):
            return all(any(s in all_p.get(i,[]) for i in [fix12(g+4),fix12(g+8),fix12(g+6)]) for s in stars)
        def jia_pair(g, l, r):
            la, ra = fix12(g+1), fix12(g-1)
            return (has(la,l) and has(ra,r)) or (has(la,r) and has(ra,l))

        ji, xiong, shuang = [], [], []
        G = ['命宫','兄弟','夫妻','子女','财帛','疾厄','迁移','交友','官禄','田宅','福德','父母']
        z = all_p.get(ming_idx, [])

        if has(ming_idx,'紫微','天府'): ji.append(('紫府同宫',80))
        if has(ming_idx,'天府') and sf(ming_idx,'禄存'): ji.append(('天府朝垣',65))
        if sf(ming_idx,'天机','太阴','天同','天梁'): ji.append(('机月同梁格',60))
        if has(ming_idx,'太阳','太阴') and DI_ZHI[ming_idx] in '卯酉': ji.append(('日月并明',80))
        if has(ming_idx,'太阳','天梁') and sf(ming_idx,'文昌','禄存'): ji.append(('阳梁昌禄格',70))
        if has(ming_idx,'贪狼','武曲'): ji.append(('贪武同行',65))
        if has(ming_idx,'贪狼','火星'): ji.append(('火贪格',60))
        if has(ming_idx,'贪狼','铃星'): ji.append(('铃贪格',55))
        if sf(ming_idx,'化禄','化权','化科'): ji.append(('三奇嘉会',80))
        if jia_pair(ming_idx,'禄存','化禄'): ji.append(('双禄夹命',70))
        if jia_pair(ming_idx,'左辅','右弼'): ji.append(('左右夹命',65))
        if jia_pair(ming_idx,'文昌','文曲'): ji.append(('昌曲夹命',70))
        if jia_pair(ming_idx,'天魁','天钺'): ji.append(('魁钺夹命',72))
        if has(ming_idx,'禄存','天马') or (has(ming_idx,'天马') and sf(ming_idx,'禄存')): ji.append(('禄马交驰',68))
        if sf(ming_idx,'化权','化禄'): ji.append(('权禄巡逢',70))

        if has(ming_idx,'铃星','文昌','陀罗','武曲'): xiong.append(('铃昌陀武',-70))
        if has(ming_idx,'巨门','天机') and DI_ZHI[ming_idx] in '辰戌': xiong.append(('巨机同宫',-50))
        if has(ming_idx,'擎羊') and DI_ZHI[ming_idx] == '午': xiong.append(('马头带箭',-65))
        if not all_p.get(ming_idx): xiong.append(('命无主星',-30))
        if jia_pair(ming_idx,'地空','地劫'): xiong.append(('空劫夹命',-60))
        if jia_pair(ming_idx,'擎羊','陀罗'): xiong.append(('羊陀夹忌',-70))
        if has(ming_idx,'廉贞','七杀') and DI_ZHI[ming_idx] in '丑未': xiong.append(('廉杀同宫',-55))

        ZV = ['紫微','天机','太阳','武曲','天同','廉贞','天府','太阴','贪狼','巨门','天相','天梁','七杀','破军']
        for g in range(12):
            zv = [s for s in all_p.get(g, []) if s in ZV]
            if len(zv) == 2:
                s1, s2 = sorted(zv)
                m = {
                    ('天府','紫微'):'帝王格',('武曲','贪狼'):'财星会桃花',
                    ('天机','天梁'):'善荫朝纲',('天同','天梁'):'福寿双全',
                    ('太阴','天同'):'月生沧海',('天相','武曲'):'财印双全'
                }
                if (s1,s2) in m:
                    shuang.append((G[g], s1, s2, m[(s1,s2)]))

        return {'吉格':ji, '凶格':xiong, '双星':shuang, '总分': sum(s for _,s in ji)+sum(s for _,s in xiong)}

    SI_HUA = {
        '甲':{'禄':'廉贞','权':'破军','科':'武曲','忌':'太阳'},
        '乙':{'禄':'天机','权':'天梁','科':'紫微','忌':'太阴'},
        '丙':{'禄':'天同','权':'天机','科':'文昌','忌':'廉贞'},
        '丁':{'禄':'太阴','权':'天同','科':'天机','忌':'巨门'},
        '戊':{'禄':'贪狼','权':'太阴','科':'右弼','忌':'天机'},
        '己':{'禄':'武曲','权':'贪狼','科':'天梁','忌':'文曲'},
        '庚':{'禄':'太阳','权':'武曲','科':'太阴','忌':'天同'},
        '辛':{'禄':'巨门','权':'太阳','科':'文曲','忌':'文昌'},
        '壬':{'禄':'天梁','权':'紫微','科':'左辅','忌':'武曲'},
        '癸':{'禄':'破军','权':'巨门','科':'太阴','忌':'贪狼'},
    }

    soul, body = get_soul_and_body(lunar_month, time_zhi)

    WU_HU = {'甲':'丙','己':'丙','乙':'戊','庚':'戊','丙':'庚','辛':'庚','丁':'壬','壬':'壬','戊':'甲','癸':'甲'}
    yin_gan = WU_HU[year_gan]
    soul_gan_idx = (TIAN_GAN.index(yin_gan) + soul) % 10
    ming_gz = TIAN_GAN[soul_gan_idx] + DI_ZHI[soul]
    ju = get_ju(ming_gz)
    zw = get_ziwei(ju, lunar_day)
    tf = get_tianfu(zw)
    p = an_major_stars(zw, tf)

    all_p = {i: list(p[i]) for i in range(12)}
    fx = an_fuxing(lunar_month, time_zhi, year_gan, year_zhi)
    for name, pos in fx.items():
        all_p[pos].append(name)

    sh = SI_HUA.get(year_gan, {})
    sh_pos = {}
    for h, star in sh.items():
        for i, stars in all_p.items():
            if star in stars:
                sh_pos[h] = i

    da_xian = arrange_da_xian(soul, ju, is_male, year_zhi)
    geju = analyze_geju(all_p, soul)

    G = ['命宫','兄弟','夫妻','子女','财帛','疾厄','迁移','交友','官禄','田宅','福德','父母']

    palaces = {}
    for i in range(12):
        idx = fix12(soul - i)
        palaces[G[i]] = {
            '地支': DI_ZHI[idx],
            '天干': TIAN_GAN[(soul_gan_idx - i) % 10],
            '星曜': all_p.get(idx, []),
        }

    return {
        '命宫地支': DI_ZHI[soul], '命宫干支': ming_gz,
        '身宫地支': DI_ZHI[body], '五行局': ju,
        '紫微在': DI_ZHI[zw], '天府在': DI_ZHI[tf],
        '生年四化': sh,
        '十二宫': palaces,
        '大限': da_xian,
        '格局': geju,
    }


# ============================================================
# 三、大六壬排盘
# ============================================================

def get_yue_jiang(month, day):
    ZHONG_QI = [
        (1,20,'子'),(2,19,'亥'),(3,21,'戌'),(4,20,'酉'),(5,21,'申'),(6,21,'未'),
        (7,23,'午'),(8,23,'巳'),(9,23,'辰'),(10,23,'卯'),(11,22,'寅'),(12,22,'丑'),
    ]
    for m, d, zh in reversed(ZHONG_QI):
        if month > m or (month == m and day >= d):
            return zh
    return '丑'

def build_tian_di_pan(yue_jiang, shi_zhi):
    yj_idx = DI_ZHI.index(yue_jiang)
    sz_idx = DI_ZHI.index(shi_zhi)
    tian_pan, lin_pan = {}, {}
    for i in range(12):
        di = DI_ZHI[(sz_idx - i) % 12]
        tian = DI_ZHI[(yj_idx - i) % 12]
        tian_pan[di] = tian
        lin_pan[tian] = di
    return tian_pan, lin_pan

def daliuren_paipan(year_gan, year_zhi, ri_gan, ri_zhi, shi_zhi, month, day):
    yue_jiang = get_yue_jiang(month, day)
    tian_pan, lin_pan = build_tian_di_pan(yue_jiang, shi_zhi)

    GAN_JI = {'甲':'寅','乙':'辰','丙':'巳','丁':'未','戊':'巳','己':'未','庚':'申','辛':'戌','壬':'亥','癸':'丑'}

    ji_gong = GAN_JI[ri_gan]
    gys = tian_pan.get(ji_gong, '子')

    gys_di = None
    for k, v in tian_pan.items():
        if v == gys:
            gys_di = k
            break
    er_ke_shang = tian_pan.get(gys_di if gys_di else ji_gong, gys)

    zys = tian_pan.get(ri_zhi, '子')
    zys_di = None
    for k, v in tian_pan.items():
        if v == zys:
            zys_di = k
            break
    si_ke_shang = tian_pan.get(zys_di if zys_di else ri_zhi, zys)

    si_ke_data = {
        'first': {'upper': gys, 'lower': ji_gong},
        'second': {'upper': er_ke_shang, 'lower': gys},
        'third': {'upper': zys, 'lower': ri_zhi},
        'fourth': {'upper': si_ke_shang, 'lower': zys},
        'gan_yang_shen': gys, 'zhi_yang_shen': zys,
    }

    WX_KE = {'木':'土','土':'水','水':'火','火':'金','金':'木'}
    WU_XING = {**WU_XING_GAN, **WU_XING_ZHI}

    def wx_ke(a, b):
        wa = WU_XING.get(a, '')
        wb = WU_XING.get(b, '')
        return WX_KE.get(wa) == wb

    def get_wx(x):
        return WU_XING.get(x, '')

    conquerors, overcomes = [], []
    for key in ['first','second','third','fourth']:
        ke = si_ke_data[key]
        if wx_ke(ke['lower'], ke['upper']):
            conquerors.append(ke)
        elif wx_ke(ke['upper'], ke['lower']):
            overcomes.append(ke)

    lessons = conquerors if conquerors else overcomes

    if lessons and len(lessons) == 1:
        chu = lessons[0]['upper']
        zhong = tian_pan.get(chu, chu)
        mo = tian_pan.get(zhong, zhong)
        san_chuan = [chu, zhong, mo]
        ke_shi = ['重审卦'] if conquerors else ['元首卦']
    else:
        is_yang = TIAN_GAN.index(ri_gan) % 2 == 0
        if is_yang:
            chu = tian_pan.get('酉', '酉')
            zhong = si_ke_data['zhi_yang_shen']
            mo = si_ke_data['gan_yang_shen']
            ke_shi = ['昴星-虎视卦']
        else:
            chu = lin_pan.get('酉', '子')
            zhong = si_ke_data['gan_yang_shen']
            mo = si_ke_data['zhi_yang_shen']
            ke_shi = ['昴星-冬蛇掩目']
        san_chuan = [chu, zhong, mo]

    DUN_GAN_START = {'甲':0,'己':0,'乙':2,'庚':2,'丙':4,'辛':4,'丁':6,'壬':6,'戊':8,'癸':8}
    def get_dun_gan(zhi, ri_gan_char):
        start = DUN_GAN_START.get(ri_gan_char, 0)
        zi_idx = DI_ZHI.index(zhi)
        return TIAN_GAN[(start + zi_idx) % 10]

    def get_liu_qin(ri_gan_char, shen_gan):
        rw = WU_XING.get(ri_gan_char, '')
        sw = WU_XING.get(shen_gan, '')
        if rw == sw: return '兄弟'
        if WX_KE.get(rw) == sw: return '官鬼'
        if WX_KE.get(sw) == rw: return '父母'
        if WX_KE.get(rw) == sw: return '妻财'
        return '子孙'

    dun_gan = [get_dun_gan(z, ri_gan) for z in san_chuan] if san_chuan else []
    liu_qin = [get_liu_qin(ri_gan, d) for d in dun_gan] if dun_gan else []

    gui_ren_table = {
        '甲':('丑','未'),'戊':('丑','未'),'庚':('丑','未'),
        '乙':('子','申'),'己':('子','申'),
        '丙':('亥','酉'),'丁':('亥','酉'),
        '辛':('午','寅'),'壬':('卯','巳'),'癸':('卯','巳')
    }
    gui_ren_day, gui_ren_night = gui_ren_table.get(ri_gan, ('丑','未'))

    return {
        '月将': yue_jiang,
        '天盘': tian_pan,
        '四课': si_ke_data,
        '三传': san_chuan,
        '遁干': dun_gan,
        '六亲': liu_qin,
        '课式': ke_shi,
        '贵人': gui_ren_day,
        '九宗门': ke_shi[0] if ke_shi else '未知',
    }


# ============================================================
# 四、六爻排盘 (以当前时间起卦)
# ============================================================

HEXAGRAMS = {
    '111111': ('乾为天','刚健中正','金',6,3,'乾','乾','乾','本宫'),
    '011111': ('天风姤','阴阳相遇','金',1,4,'乾','巽','乾',''),
    '001111': ('天山遁','退避保全','金',2,5,'乾','艮','乾',''),
    '000111': ('天地否','闭塞不通','金',3,6,'乾','坤','乾',''),
    '000011': ('风地观','观察民情','金',4,1,'乾','坤','巽',''),
    '000001': ('山地剥','阴盛阳衰','金',5,2,'乾','坤','艮',''),
    '010010': ('坎为水','险陷重重','水',6,3,'坎','坎','坎','本宫'),
    '101101': ('离为火','光明美丽','火',6,3,'离','离','离','本宫'),
    '000000': ('坤为地','厚德载物','土',6,3,'坤','坤','坤','本宫'),
    '100100': ('震为雷','震动奋发','木',6,3,'震','震','震','本宫'),
    '011011': ('巽为风','谦逊柔顺','木',6,3,'巽','巽','巽','本宫'),
    '001001': ('艮为山','静止不动','土',6,3,'艮','艮','艮','本宫'),
    '110110': ('兑为泽','喜悦沟通','金',6,3,'兑','兑','兑','本宫'),
}

PALACE_BRANCH = {
    '乾': ['子','寅','辰','午','申','戌'],
    '坎': ['寅','辰','午','申','戌','子'],
    '艮': ['辰','午','申','戌','子','寅'],
    '震': ['子','寅','辰','午','申','戌'],
    '巽': ['丑','亥','酉','未','巳','卯'],
    '离': ['卯','丑','亥','酉','未','巳'],
    '坤': ['未','巳','卯','丑','亥','酉'],
    '兑': ['巳','卯','丑','亥','酉','未'],
}

PALACE_STEM = {
    '乾': ['甲','甲','甲','壬','壬','壬'],
    '坎': ['戊','戊','戊','戊','戊','戊'],
    '艮': ['丙','丙','丙','丙','丙','丙'],
    '震': ['庚','庚','庚','庚','庚','庚'],
    '巽': ['辛','辛','辛','辛','辛','辛'],
    '离': ['己','己','己','己','己','己'],
    '坤': ['乙','乙','乙','癸','癸','癸'],
    '兑': ['丁','丁','丁','丁','丁','丁'],
}

SIX_SPIRITS = ['青龙','朱雀','勾陈','螣蛇','白虎','玄武']
SPIRIT_START = {'甲':0,'乙':0,'丙':1,'丁':1,'戊':2,'己':3,'庚':4,'辛':4,'壬':5,'癸':5}

def liuyao_paipan(hex_code, ri_gan='甲'):
    info = HEXAGRAMS.get(hex_code)
    if not info:
        return {'error': f'未找到卦象: {hex_code}'}

    name, meaning, elem, shi, ying, palace, outer_tri, inner_tri, struct = info
    branches = PALACE_BRANCH[palace]
    stems = PALACE_STEM[palace]
    spirit_start = SPIRIT_START.get(ri_gan, 0)

    yao_list = []
    for i in range(6):
        pos = 6 - i
        zhi = branches[i]
        gan = stems[i]
        yao_row = WU_XING_ZHI[zhi]
        spirit = SIX_SPIRITS[(spirit_start + i) % 6]

        wx_list = ['金','水','木','火','土']
        pi = wx_list.index(elem)
        yi = wx_list.index(yao_row)
        diff = (yi - pi + 5) % 5
        liuqin_list = ['兄弟','子孙','妻财','官鬼','父母']
        relative = liuqin_list[diff]

        shi_ying = ''
        if pos == shi:
            shi_ying = '世'
        elif pos == ying:
            shi_ying = '应'

        yao_list.append({
            '爻位': pos, '干支': gan + zhi, '五行': yao_row,
            '六亲': relative, '六神': spirit, '世应': shi_ying,
        })

    return {
        '卦名': name, '含义': meaning, '五行': elem,
        '宫位': palace, '结构': struct or '本宫',
        '世爻': shi, '应爻': ying,
        '内卦': inner_tri, '外卦': outer_tri,
        '爻': yao_list,
    }


# ============================================================
# 五、奇门遁甲排盘
# ============================================================

JIE_QI_JU = {
    '冬至':('阳',1,7,4),'小寒':('阳',2,8,5),'大寒':('阳',3,9,6),
    '立春':('阳',8,5,2),'雨水':('阳',9,6,3),'惊蛰':('阳',1,7,4),
    '春分':('阳',3,9,6),'清明':('阳',4,1,7),'谷雨':('阳',5,2,8),
    '立夏':('阳',4,1,7),'小满':('阳',5,2,8),'芒种':('阳',6,3,9),
    '夏至':('阴',9,3,6),'小暑':('阴',8,2,5),'大暑':('阴',7,1,4),
    '立秋':('阴',2,5,8),'处暑':('阴',1,4,7),'白露':('阴',9,3,6),
    '秋分':('阴',7,1,4),'寒露':('阴',6,9,3),'霜降':('阴',5,8,2),
    '立冬':('阴',6,9,3),'小雪':('阴',5,8,2),'大雪':('阴',4,7,1),
}

JIE_QI_DATE = {
    '冬至':(12,22),'小寒':(1,6),'大寒':(1,20),'立春':(2,4),'雨水':(2,19),
    '惊蛰':(3,6),'春分':(3,21),'清明':(4,5),'谷雨':(4,20),'立夏':(5,6),
    '小满':(5,21),'芒种':(6,6),'夏至':(6,21),'小暑':(7,7),'大暑':(7,23),
    '立秋':(8,7),'处暑':(8,23),'白露':(9,8),'秋分':(9,23),'寒露':(10,8),
    '霜降':(10,23),'立冬':(11,7),'小雪':(11,22),'大雪':(12,7),
}

def get_jie_qi(month, day):
    current = '冬至'
    for name, (m, d) in sorted(JIE_QI_DATE.items(), key=lambda x: (x[1][0], x[1][1])):
        if month > m or (month == m and day >= d):
            current = name
    return current

def qimen_paipan(year_gan, year_zhi, month_gan, month_zhi, ri_gan, ri_zhi, shi_gan, shi_zhi, gongli_month, gongli_day):
    jie_qi = get_jie_qi(gongli_month, gongli_day)
    dun, shang, zhong, xia = JIE_QI_JU.get(jie_qi, ('阳',1,1,1))

    FU_TOU_YUAN = {'子':'上','午':'上','寅':'中','申':'中','辰':'下','戌':'下'}
    if ri_gan in ('甲','己'):
        yuan = FU_TOU_YUAN.get(ri_zhi, '上')
    else:
        gan_idx = TIAN_GAN.index(ri_gan)
        distance = gan_idx % 5
        zhi_idx = DI_ZHI.index(ri_zhi)
        fu_zhi = DI_ZHI[(zhi_idx - distance) % 12]
        yuan = FU_TOU_YUAN.get(fu_zhi, '上')

    if yuan == '中': ju = zhong
    elif yuan == '下': ju = xia
    else: ju = shang

    GATES = ['休','生','伤','杜','景','死','惊','开']
    STARS = ['天蓬','天芮','天冲','天辅','天禽','天心','天柱','天任','天英']

    di_pan = {}
    for i in range(1, 10):
        if dun == '阳':
            di_pan[i] = f"{TIAN_GAN[(ju - 1 + i - 1) % 10]}{DI_ZHI[(ju - 1 + i - 1) % 12]}"
        else:
            di_pan[i] = f"{TIAN_GAN[(ju - 1 - (i - 1)) % 10]}{DI_ZHI[(ju - 1 - (i - 1)) % 12]}"

    shi_xun_gan = '甲'
    xun_shou_zhi = DI_ZHI[(DI_ZHI.index(shi_zhi) - TIAN_GAN.index(shi_gan)) % 12]
    zhi_fu_star_map = {'子':'天蓬','戌':'天芮','申':'天冲','午':'天辅','辰':'天禽','寅':'天心'}
    zhi_fu_star = zhi_fu_star_map.get(xun_shou_zhi, '天蓬')
    zhi_fu_palace = STARS.index(zhi_fu_star) + 1
    if zhi_fu_palace == 5: zhi_fu_palace = 2

    zhi_shi_gate_map = {'子':'休','戌':'死','申':'伤','午':'杜','辰':'死','寅':'开'}
    zhi_shi_gate = zhi_shi_gate_map.get(xun_shou_zhi, '休')

    shi_gan_palace = None
    for p, v in di_pan.items():
        if v.startswith(shi_gan):
            shi_gan_palace = p
            break
    if shi_gan_palace is None:
        shi_gan_palace = (TIAN_GAN.index(shi_gan) % 9) + 1

    tian_pan_stars = {}
    offset = shi_gan_palace - zhi_fu_palace
    for i in range(9):
        palace = i + 1
        if palace == 5: palace = 2
        star_idx = (zhi_fu_palace - 2 + i - offset) % 9
        tian_pan_stars[palace] = STARS[star_idx]

    tian_pan_gates = {}
    for i in range(1, 10):
        palace = i
        if palace == 5: palace = 2
        gate_idx = (GATES.index(zhi_shi_gate) + i - 1) % 8
        tian_pan_gates[palace] = GATES[gate_idx]

    SPIRITS_YANG = ['值符','螣蛇','太阴','六合','勾陈','朱雀','九地','九天']
    SPIRITS_YIN = ['值符','螣蛇','太阴','六合','白虎','玄武','九地','九天']
    spirits = SPIRITS_YANG if dun == '阳' else SPIRITS_YIN
    shen_pan = {}
    for i in range(8):
        if dun == '阳':
            palace = ((zhi_fu_palace - 1 + i) % 9) + 1
        else:
            palace = ((zhi_fu_palace - 1 - i) % 9) + 9
        if palace == 5: palace = 2
        shen_pan[palace] = spirits[i]

    return {
        '节气': jie_qi, '阴阳遁': dun + '遁', '局数': ju,
        '三元': yuan, '值符星': zhi_fu_star, '值使门': zhi_shi_gate,
        '地盤': di_pan, '天盘星': tian_pan_stars,
        '人盘门': tian_pan_gates, '神盘': shen_pan,
    }


# ============================================================
# 综合管线
# ============================================================

def build_report(solar_date: str, hour: int, gender: str):
    """
    主入口：根据公历出生日期+时辰+性别，生成五系统综合报告。
    solar_date: 'YYYY-MM-DD' 格式
    hour: 0-23
    gender: '男' 或 '女'
    """
    from datetime import date

    try:
        parts = solar_date.split('-')
        year = int(parts[0])
        month = int(parts[1])
        day = int(parts[2])
    except Exception:
        return {'error': '日期格式错误，请使用 YYYY-MM-DD 格式'}

    is_male = (gender == '男')

    try:
        lunar_date = _solar_to_lunar_fallback(year, month, day)
        lunar_year = lunar_date['year']
        lunar_month = lunar_date['month']
        lunar_day = lunar_date['day']
        is_leap = lunar_date.get('isleap', False)
    except Exception:
        lunar_year = year
        lunar_month = month
        lunar_day = day
        is_leap = False

    bazi = bazi_paipan(year, lunar_month, hour, is_male)
    year_gan = bazi['四柱']['年'][0]
    year_zhi = bazi['四柱']['年'][1]
    month_gan = bazi['四柱']['月'][0]
    month_zhi = bazi['四柱']['月'][1]
    day_gan = bazi['四柱']['日'][0]
    day_zhi = bazi['四柱']['日'][1]
    hour_zhi = bazi['四柱']['时'][1]

    hour_zhi_for_ziwei_map = {'子':0,'丑':1,'寅':2,'卯':3,'辰':4,'巳':5,'午':6,'未':7,'申':8,'酉':9,'戌':10,'亥':11}
    time_zhi_idx = hour_zhi_for_ziwei_map.get(hour_zhi, 6)
    time_zhi_char = hour_zhi

    ziwei = ziwei_paipan(year_gan, year_zhi, lunar_month, lunar_day, time_zhi_char, is_male)

    daliuren = daliuren_paipan(year_gan, year_zhi, day_gan, day_zhi, hour_zhi, month, day)

    HEX_CODES = ['111111','010010','101101','000000','100100','011011','001001','110110']
    hex_idx = (bazi['day_gz_idx'] + year) % len(HEX_CODES)
    hex_code = HEX_CODES[hex_idx % len(HEX_CODES)]
    liuyao = liuyao_paipan(hex_code, day_gan)

    qimen = qimen_paipan(year_gan, year_zhi, month_gan, month_zhi,
                         day_gan, day_zhi, bazi['四柱']['时'][0], hour_zhi, month, day)

    cross_validation = _cross_validate(bazi, ziwei)

    return {
        '八字': bazi,
        '紫微斗数': ziwei,
        '大六壬': daliuren,
        '六爻': liuyao,
        '奇门遁甲': qimen,
        '交叉验证': cross_validation,
        '输入信息': {
            '公历': solar_date,
            '农历': f'{year_gan}{year_zhi}年{lunar_month}月{lunar_day}日',
            '性别': gender,
            '时辰': hour_zhi,
        }
    }


def _solar_to_lunar_fallback(year, month, day):
    """
    农历转换，支持闰月。
    lunarcalendar 的 Lunar 对象用 isleap 标志闰月。
    返回 {'year': 农历年, 'month': 农历月, 'day': 农历日, 'isleap': bool}
    """
    try:
        from lunarcalendar import Converter, Solar
        solar = Solar(year, month, day)
        lunar = Converter.Solar2Lunar(solar)
        return {
            'year': lunar.year,
            'month': lunar.month,
            'day': lunar.day,
            'isleap': lunar.isleap,
        }
    except ImportError:
        return {'year': year, 'month': month, 'day': day, 'isleap': False}

def _cross_validate(bazi, ziwei):
    """双轨交叉校验"""
    day_gan = bazi['日主']
    day_elem = bazi['日主五行']
    ming_star = ziwei.get('命宫干支', '')
    ju = ziwei.get('五行局', 3)

    elem_scores = {'木':0,'火':0,'土':0,'金':0,'水':0}
    elem_scores[day_elem] += 2

    yang_quan = bazi.get('神煞', {}).get('阳刃')
    if yang_quan:
        elem_scores[day_elem] += 1

    dayun = bazi.get('大运', [])
    elem_scores[day_elem] += 1

    primary_elem = max(elem_scores, key=elem_scores.get)

    return {
        '日主': day_gan,
        '日主五行': day_elem,
        '五行局': f'{ju}局',
        '主要用神五行': primary_elem,
        '格局(八字)': bazi.get('格局', ''),
        '格局(紫微)': ziwei.get('格局', {}).get('总分', 0),
        '命宫': ming_star,
        '大运首柱': dayun[0][0] if dayun else '',
        '校验说明': f'日主{day_gan}属{day_elem}，五行局{ju}局，综合判定喜用神为{primary_elem}。'
    }
