import datetime
import os
import re
from main import DoorParams, generate_door



def Render(string_params):
    """
    1. Готовим папку с договором ('TDOT'+ date)
    2. Готовим наружную dxf через scale и сохраняем в подготовленной папке
    3. Готовим внутреннюю dxf через scale и сохраняем в подготовленной папке
    4. Находим текстуру для наружной панели и сохраняем в подготовленной папке
    5. Находим текстуру для внутренней панели и сохраняем в подготовленной папке
    6. находим файлы для фурнитуры и петель
    7. Коробка
    8. формируем строку для запуска generate_door(params)
    

    Args:
        start_string (_type_): _description_
    """
    model=string_params['model']
    width=string_params['01_Ширина']
    height=string_params['02_Высота']
    side=string_params['03_Петли']
    out_color=string_params['04_Лицо (цвет)']
    out_pic=string_params['05_Лицо (рисунок)']  
    in_pic=string_params['07_Внутр. отделка (рисунок)']
    in_color=string_params['06_Внутр. отделка (цвет)']
    furniture=string_params['08_Фурнитура']
    tdot=string_params['TDOT']
    zff=string_params['zff']
    pff=string_params['pff']
    vff=string_params['vff']
    peep=string_params['peep']
    peep_offset=string_params['peep_offset']    
    adv_lock=string_params['adv_lock']
    latch=string_params['latch']
    options=string_params['options']
    advance_options=string_params['advance_options']
    trim_color=string_params['11_Обналичка (цвет)']
    
    
    
    # Пути
    current_dir = os.path.dirname(os.path.abspath(__file__))
    FURNITURE_PATH = os.path.join(current_dir, "furniture")
    METAL_TEXTURE_PATH=os.path.join(current_dir, "textures", "metal_color")
    PVC_TEXTURE_PATH= os.path.join(current_dir, "textures", "pvc_color")
    DXF_PATH=os.path.join(current_dir, "Pic")
    DECOR_PATH=os.path.join(current_dir, "decor")
    
    
    
    # Путь к петле
    hinge_path = os.path.join(FURNITURE_PATH, "hinge", "pelta.stl")
    
    
    
    
    # --- НОВАЯ ЛОГИКА ОПРЕДЕЛЕНИЯ ТИПА ДВЕРИ И ЦВЕТОВ ---
    is_mdf_door = 'PP' in model or 'NEXT' in model
        
    metal_color = None
    for option in options:
        match = re.search(r'Цвет металла (.+?)_выбирать', option)
        if match:
            metal_color = match.group(1)  # "Колоре графит"
            break  
    
    hings_count=2
    if "3" in side:
        hings_count=3
    
    if 'L' in side:
        side='L'
    else:
        side='R'
    
    
    
    order_path=make_folder(tdot, current_dir)
    out_dxf_name=make_scale_dxf(out_pic, int(width), int(height), DXF_PATH, order_path, 'out')
    in_dxf_name=make_scale_dxf(in_pic, int(width), int(height), DXF_PATH, order_path, 'in')    
    
    if is_mdf_door:
        # Сценарий 1: Дверь с MDF панелью (PP, NEXT)
        frame_metal = False # Указываем, что это не полностью металлическая коробка, а есть обналичка
        
        # Наружная панель - цвет из '04_Лицо (цвет)' (ПВХ)
        texture_path = os.path.join(PVC_TEXTURE_PATH, out_color, f"{out_color}_BaseColor.png")
        
        # Обналичка - цвет из '11_Обналичка (цвет)' (ПВХ)
        casing_texture_path = os.path.join(PVC_TEXTURE_PATH, trim_color, f"{trim_color}_BaseColor.png") if trim_color else texture_path
        
        # Коробка (видна изнутри) и петли - цвет из 'options' (металл)
        frame_and_hinge_color = metal_color
        frame_and_hinge_base_path = METAL_TEXTURE_PATH
    else:
        # Сценарий 2: Металлическая дверь (MP и другие)
        frame_metal = True # Полностью металлическая конструкция
        
        # Наружная панель, коробка и петли - цвет из '04_Лицо (цвет)' (металл)
        texture_path = os.path.join(METAL_TEXTURE_PATH, out_color, f"{out_color}_BaseColor.png")
        casing_texture_path = texture_path # Для металлических дверей это одно и то же
        frame_and_hinge_color = out_color
        # ВАЖНО: Для MP дверей цвет всегда берется из опций (metal_color), а не из out_color
        texture_path = os.path.join(METAL_TEXTURE_PATH, metal_color, f"{metal_color}_BaseColor.png")
        casing_texture_path = texture_path # Внешняя часть коробки имеет тот же цвет
        frame_and_hinge_color = metal_color # Внутренняя часть коробки и петли - тоже
        frame_and_hinge_base_path = METAL_TEXTURE_PATH
    
    
    # Находим файлы для фурнитуры    
    handle_stl,plate_stl,latch_stl,plate_stl2=get_furniture_set(furniture)
    
    
    # Находим файл коробки
    
    if 'SNEGIR' in model:
        frame_folder=os.path.join(current_dir, "frame", "SNEGIR", 'out')
        frame_stl=frame_folder+'//'+f'Snegir_Pro_out_H{height}_B{width}'+'.stl'
    elif "S.OMEGA" in model:
        frame_folder=os.path.join(current_dir, "frame", "S_OMEGA")
        frame_stl=frame_folder+'//'+f'S.Omega_Delta_H{height}_B{width}'+'.stl'
    else:
        frame_folder=os.path.join(current_dir, "frame", "DELTA")
        frame_stl=frame_folder+'//'+f'Gasparini_E5_H{height}_B{width}'+'.stl'
    
    # Глазок
    peephole_path=os.path.join(current_dir, "furniture/Peep.obj")
    if peep_offset:
        peephole_pos="offset"
    else:peephole_pos="center"
    
    # ADV_Lock
    adv_lock=True
    
    # Latch
    latch=True
    
    # --- КЛЮЧЕВОЕ ИЗМЕНЕНИЕ ---
    # Рассчитываем реальные размеры полотна, вычитая зазор (50мм)
    # Эти размеры будут использоваться для построения 3D-модели.
    CLEARANCE = 50.0
    panel_width = float(width) - CLEARANCE
    panel_height = float(height) - CLEARANCE

    # Формируем пути к текстурам для передачи в DoorParams
    frame_finish_texture_path = os.path.join(frame_and_hinge_base_path, frame_and_hinge_color, f"{frame_and_hinge_color}_BaseColor.png")
    texture_path_inner = os.path.join(PVC_TEXTURE_PATH, in_color, f"{in_color}_BaseColor.png")
    
    params=DoorParams(
        dxf_path=out_dxf_name,
        texture_path=texture_path,
        dxf_path_inner=in_dxf_name,
        texture_path_inner=texture_path_inner,
        output_path=f"{order_path}/door",
        width=panel_width,
        height=panel_height,
        pff=pff,
        zff=zff,
        vff=vff,
        side=side,
        hinge_stl=hinge_path,
        hinge_finish=frame_finish_texture_path,
        hinge_count=hings_count,
        handle_path=handle_stl,
        # handle_finish="", # Эти поля больше не используются в DoorParams
        plate_path=plate_stl,
        # plate_finish="",
        plate_path2=plate_stl2,
        # plate_finish2="",
        latch_path=latch_stl,
        # latch_finish="",
        frame_metal=frame_metal,
        frame_stl=frame_stl,
        frame_finish=casing_texture_path, # Для обналички/внешней части коробки
        frame_inner_finish=frame_finish_texture_path, # Для внутренней части коробки
        wall_texture_path=DECOR_PATH+"/wall.jpg",
        floor_texture_path=DECOR_PATH+"/floor.jpg",
        wall_texture_path_inner=DECOR_PATH+"/wall.jpg",
        floor_texture_path_inner=DECOR_PATH+"/floor.jpg",
        peephole_path=peephole_path,
        peephole_pos=peephole_pos
    )
    generate_door(params)
    

def make_folder(tdot, current_dir):
    base_dir = current_dir+"/ORDERS"
    now = datetime.datetime.now()
    timestamp = now.strftime("%Y%m%d%H%M%S")
    folder_path = os.path.join(base_dir, f"{tdot}_{timestamp}")
    try:
        os.makedirs(folder_path, exist_ok=False)
        return folder_path
    except FileExistsError:
        print(f"Ошибка: папка {folder_path} уже существует (3D)")
        return None
    except PermissionError:
        print(f"Ошибка: недостаточно прав для создания папки {folder_path} (3D)")
        return None
    except Exception as e:
        print(f"Ошибка: {e} (3D)")
        return None

def make_scale_dxf(name_dxf, width, height, dxf_path, order_path, inout):
    from scale import scale_panel_by_opening
    
    # Формируем имя исходного и конечного файла
    source_filename = f"{name_dxf}_{inout}.dxf"
    output_filename = f"{name_dxf}_{inout}.dxf"
    
    source_path = os.path.join(dxf_path, source_filename)
    final_output_path = os.path.join(order_path, output_filename)

    opening_width=int(width)
    opening_height=int(height)
    
    scale_panel_by_opening(source_path, order_path, opening_width, opening_height, output_filename=output_filename)
    return final_output_path


def get_furniture_set(furniture_abbr):
  
  
    
    """
    Возвращает 4 элемента комплекта фурнитуры в строго заданном порядке:
    handle_stl, plate_stl, latch_stl, plate_stl2
    
    Args:
        furniture_abbr (str): Аббревиатура комплекта
    
    Returns:
        tuple: (handle_stl, plate_stl, latch_stl, plate_stl2)
    """
    
    # Словарь со всеми комплектами - порядок элементов строго соблюдается!
    furniture_sets = {
        "ХКР_МОН_ALFA": [
            "Handle_INSPECTOR 93, Intecron_cr.obj",  # handle_stl
            "Nakl_cyl_ Intecron_MOH-L F_cr.obj",      # plate_stl
            "Pov_50mm_plast_cr.obj",                  # latch_stl
            "Nakl_suv_so_sht_Intecron_cr.obj"         # plate_stl2
        ],
        "ХКР_МОН 3D_ALFA": [
            "Handle_Apecs H-1582_cr.obj",             # handle_stl
            "Nakl_suv_so_sht_Intecron_cr.obj",        # plate_stl
            "Pov_50mm_plast_cr.obj",                  # latch_stl
            "Nakl_suv_so_sht_Intecron_cr.obj"         # plate_stl2
        ],
        "ЧКВ_AP15_AP15": [
            "Handle_Apecs H-1582_bl.obj",             # handle_stl
            "Nakl_shtok_Apecs DP-15_bl.obj",          # plate_stl
            "Pov_75mm_Apecs TT-1516.mini_bl.obj",     # latch_stl
            "Nakl_cyl_Avers DP-15.mini_bl.obj"        # plate_stl2
        ],
        "ХКР_МОН_BOSTON": [
            "Handle_BOSTON AR SN_CP-3_cr.obj",        # handle_stl
            "Nakl_cyl_ Intecron_MOH-L F_cr.obj",      # plate_stl
            "Pov_50mm_plast_cr.obj",                  # latch_stl
            "Nakl_suv_so_sht_Intecron_cr.obj"         # plate_stl2
        ],
        "ХКР_БН МОН_ALFA": [
            "Handle_INSPECTOR 93, Intecron_cr.obj",   # handle_stl
            "brn_pustotelaya_cr.obj",                 # plate_stl
            "Pov_50mm_plast_cr.obj",                  # latch_stl
            "Nakl_suv_so_sht_Intecron_cr.obj"         # plate_stl2
        ],
        "ХКР_БН МОН_BOSTON": [
            "Handle_BOSTON AR SN_CP-3_cr.obj",        # handle_stl
            "brn_pustotelaya_cr.obj",                 # plate_stl
            "Pov_50mm_plast_cr.obj",                  # latch_stl
            "Nakl_suv_so_sht_Intecron_cr.obj"         # plate_stl2
        ],
        "ЧКВ_БН AP15_AP15": [
            "Handle_Apecs H-1582_bl.obj",             # handle_stl
            "brn_Avers Pro 50_11-DP-15_bl.obj",       # plate_stl
            "Pov_75mm_Apecs TT-1516.mini_bl.obj",     # latch_stl
            "Nakl_cyl_Avers DP-15.mini_bl.obj"        # plate_stl2
        ],
        "ХКВ_БН TORXL_TORXL": [
            "Handle_Apecs H-1582_cr.obj",             # handle_stl
            "brn_Avers Pro 50_11-DP-15_cr.obj",       # plate_stl
            "Pov_75mm_Apecs TT-1516-8_75-CRS_cr.obj", # latch_stl
            "Nakl_suv_s_avt_sht_Apecs_cr.obj"         # plate_stl2
        ],
        "ХКВ_TORXL_TORXL": [
            "Handle_Apecs H-1582_cr.obj",             # handle_stl
            "Nakl_shtok_Fuaro ESC 486_cr.obj",        # plate_stl
            "Pov_75mm_Apecs TT-1516-8_75-CRS_cr.obj", # latch_stl
            "Nakl_suv_s_avt_sht_Apecs_cr.obj"         # plate_stl2
        ],
        "ХКР_МОН 3D_LARGO": [
            "Handle_LARGO RM SN_CP_cr.obj",           # handle_stl
            "Nakl_suv_Intecron_MOH-3D_cr.obj",        # plate_stl
            "Pov_50mm_plast_cr.obj",                  # latch_stl
            "Nakl_suv_Krit_Kl_C13_22_cr.obj"          # plate_stl2
        ],
        "ХКР_БН КлС _LARGO": [
            "Handle_LARGO RM SN_CP_cr.obj",           # handle_stl
            "brn_26_cr.obj",                          # plate_stl
            "Pov_50mm_plast_cr.obj",                  # latch_stl
            "Nakl_suv_Krit_Kl_C13_cr.obj"             # plate_stl2
        ],
        "ХКР_МОН 3D_PAVA": [
            "Handle_Pava LDР42-1CP-8 TECH)_cr.obj",   # handle_stl
            "Nakl_suv_Intecron_MOH-3D_cr.obj",        # plate_stl
            "Pov_50mm_plast_cr.obj",                  # latch_stl
            "Nakl_suv_Krit_Kl_C13_cr.obj"             # plate_stl2
        ],
        "ХКР_БН КлС_PAVA": [
            "Handle_Pava LDР42-1CP-8 TECH)_cr.obj",   # handle_stl
            "brn_26_cr.obj",                          # plate_stl
            "Pov_50mm_plast_cr.obj",                  # latch_stl
            "Nakl_suv_Krit_Kl_C13_cr.obj"             # plate_stl2
        ],
        "ХКР_МОН_PAVA": [
            "Handle_Pava LDР42-1CP-8 TECH)_cr.obj",   # handle_stl
            "Nakl_suv_Intecron_MOH-3D_cr.obj",        # plate_stl
            "Pov_50mm_plast_cr.obj",                  # latch_stl
            "Nakl_suv_Krit_Kl_C13_cr.obj"             # plate_stl2
        ],
        "ЧКВ_USS_SKY": [
            "Handle_Armadillo SKY USS BL-26_bl.obj",  # handle_stl
            "Nakl_suv_Armadillo PS Protector_USS BL_bl.obj",  # plate_stl
            "Pov_75mm_Armadilo BKW8_USS BL-26_bl.obj",        # latch_stl
            "Nakl_suv_Armadillo PS Protector_USS BL_bl.obj"   # plate_stl2
        ],
        "ЧКВ_БН USS_SKY": [
            "Handle_Armadillo SKY USS BL-26_bl.obj",  # handle_stl
            "brn_Armadillo Protector_USS BL (42983)_bl.obj",  # plate_stl
            "Pov_75mm_Armadilo BKW8_USS BL-26_bl.obj",        # latch_stl
            "Nakl_suv_Armadillo PS Protector_USS BL_bl.obj"   # plate_stl2
        ],
        "ХКВ_БН USS_SKY": [
            "Handle_Armadillo SKY USS BL-26_cr.obj",  # handle_stl
            "brn_Armadillo Protector_USS BL (42983)_cr.obj",  # plate_stl
            "Pov_75mm_Armadilo BKW8_USS BL-26_cr.obj",        # latch_stl
            "Nakl_suv_Armadillo PS Protector_USS BL_cr.obj"   # plate_stl2
        ],
        "ХКР_БН КлС_KEA": [
            "Handle_KEA (20341)_cr.obj",              # handle_stl
            "brn_26_cr.obj",                          # plate_stl
            "Pov_50mm_plast_cr.obj",                  # latch_stl
            "Nakl_suv_Krit_Kl_C13_cr.obj"             # plate_stl2
        ],
        "ХКР_БН КлС_HOPPE": [
            "Handle_Hoppe vitoria (65892)_cr.obj",    # handle_stl
            "brn_26_cr.obj",                          # plate_stl
            "Pov_50mm_plast_cr.obj",                  # latch_stl
            "Nakl_suv_Krit_Kl_C13_22_cr.obj"          # plate_stl2
        ]
    }
    
    # Получаем список файлов для аббревиатуры
    files = furniture_sets.get(furniture_abbr)
    current_dir = os.path.dirname(os.path.abspath(__file__))
    BASE_PATH = os.path.join(current_dir, "furniture")
    if files and len(files) >= 4:
        # Добавляем базовый путь к каждому файлу
        return (
            os.path.join(BASE_PATH, files[0]),  # handle_stl
            os.path.join(BASE_PATH, files[1]),  # plate_stl
            os.path.join(BASE_PATH, files[2]),  # latch_stl
            os.path.join(BASE_PATH, files[3])   # plate_stl2
        )
    else:
        print(f"Ошибка: Аббревиатура '{furniture_abbr}' не найдена")
        return (None, None, None, None)
    
    
if __name__ == "__main__":
    string_params= {'model': 'ULTIMATUM PRO PP',
                    '01_Ширина': '1000',
                    '02_Высота': '2100',
                    '03_Петли': '3L',
                    'count': 1,
                    'notes': '',
                    'order_name': 'test_zak',
                    'write_to_DB': True,
                    'manager': 'СосновцевДА',
                    '04_Лицо (цвет)': 'ПВХ Дуб крафт золотой',
                    '05_Лицо (рисунок)': 'D13',
                    '06_Внутр. отделка (цвет)': 'ЛКП Бирюза',
                    '07_Внутр. отделка (рисунок)': 'D13',
                    '08_Фурнитура': 'ХКР_МОН_ALFA',
                    '09_Монтаж': 'НАКЛ', 
                    '10_Обналичка': 'НУ-1', 
                    '11_Обналичка (цвет)': 'ПВХ Дуб крафт золотой', 
                    'peep': True, 
                    'peep_offset': False, 
                    'options': ['Цвет металла черный шелк_выбирать для РР'], 
                    'advance_options': ['Цвет металла черный шелк_выбирать для РР'], 
                    'adv_lock': True, 
                    'latch': True, 
                    'vff': 85, 
                    'zff': 85, 
                    'pff': 85, 
                    'ff_pic': '', 
                    'hff': '2285', 
                    'head': False, 
                    'head_type': 'обычная', 
                    'head_pic_out': 'Без рисунка 10 мм', 
                    'head_pic_in': 'Без рисунка 6 мм', 
                    'height_head': 0, 
                    'percent_base_price': 0, 
                    'price_type': 'Волгоград РРЦ', 
                    'TDOT': '11112', 
                    'cost': 109013.0}
    #string_params['hinge_count']=3
 

 
    Render(string_params)
    