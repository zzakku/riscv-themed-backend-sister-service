# app/riscv_executor.py
import time
import random
import logging
from typing import List, Dict, Any, Tuple
from concurrent.futures import ThreadPoolExecutor
import requests

logger = logging.getLogger(__name__)

# Пул потоков для асинхронной обработки
executor = ThreadPoolExecutor(max_workers=10)

class RiscVExecutor:
    """Минимальный исполнитель RISC-V команд"""
    
    COMMAND_HANDLERS = {
        "ADD Immediate": lambda rs, imm: rs + imm,
        "SUBtract Immediate": lambda rs, imm: rs - imm,
        "Shift Right Logical Immediate": lambda rs, imm: rs >> imm,
        "Shift Left Logical Immediate": lambda rs, imm: rs << imm,
        "NOT": lambda rs, imm: ~rs,
        "XOR Immediate": lambda rs, imm: rs ^ imm,
        "Bit-wise AND Immediate": lambda rs, imm: rs & imm,
        "Bit-wise OR Immediate": lambda rs, imm: rs | imm,
    }
    
    @staticmethod
    def execute_program_with_delay(init_t1: int, init_t2: int,
                                  commands_with_operands: List[Dict[str, Any]]) -> Tuple[int, int]:
        """Выполнение программы с задержкой 5-10 секунд"""
        # Задержка
        delay = random.uniform(5, 10)
        logger.info(f"Задержка: {delay:.2f}с")
        time.sleep(delay)
        
        # Выполнение команд
        registers = [init_t1, init_t2]
        
        for cmd in commands_with_operands:
            com_name = cmd['com_name']
            rs_num = cmd['rs_num'] - 1
            rd_num = cmd['rd_num'] - 1
            operand = cmd['operand']
            
            rs_value = registers[rs_num]
            
            # Выполняем команду
            if com_name == "ADD Immediate":
                result = rs_value + operand
            elif com_name == "SUBtract Immediate":
                result = rs_value - operand
            elif com_name == "Shift Right Logical Immediate":
                result = rs_value >> operand
            elif com_name == "Shift Left Logical Immediate":
                result = rs_value << operand
            elif com_name == "NOT":
                result = ~rs_value
            elif com_name == "XOR Immediate":
                result = rs_value ^ operand
            elif com_name == "Bit-wise AND Immediate":
                result = rs_value & operand
            elif com_name == "Bit-wise OR Immediate":
                result = rs_value | operand
            else:
                raise ValueError(f"Неизвестная команда: {com_name}")
            
            registers[rd_num] = result
        
        return registers[0], registers[1]


def execute_and_callback_async(program_id: int, init_t1: int, init_t2: int,
                              commands: List[Dict[str, Any]], 
                              callback_url: str, 
                              api_key: str = None):
    """Асинхронное выполнение с отправкой результата"""
    try:
        logger.info(f"Начинаем выполнение программы {program_id}")
        
        # Выполняем с задержкой
        res_t1, res_t2 = RiscVExecutor.execute_program_with_delay(init_t1, init_t2, commands)
        
        logger.info(f"Программа {program_id} выполнена: T1={res_t1}, T2={res_t2}")
        
        # Отправляем результат на callback
        if callback_url:
            send_callback(program_id, res_t1, res_t2, callback_url, api_key)
        
    except Exception as e:
        logger.error(f"Ошибка в программе {program_id}: {e}")
        # Можно также отправлять ошибку на callback


def send_callback(program_id: int, res_t1: int, res_t2: int, 
                 callback_url: str, api_key: str = None):
    """Отправка результата на callback URL"""
    try:
        headers = {'Content-Type': 'application/json'}
        
        # Примитивная авторизация через X-API-Key
        if api_key:
            headers['X-API-Key'] = api_key
        
        data = {
            'program_id': program_id,
            'res_t1': res_t1,
            'res_t2': res_t2,
            'status': 'executed'
        }
        
        response = requests.put(callback_url, json=data, headers=headers, timeout=10)
        
        if response.status_code == 200:
            logger.info(f"Результат {program_id} отправлен на {callback_url}")
        else:
            logger.warning(f"Ошибка отправки {program_id}: {response.status_code}")
            
    except Exception as e:
        logger.error(f"Ошибка отправки callback для {program_id}: {e}")