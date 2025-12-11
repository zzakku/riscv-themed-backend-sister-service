# app/views.py
import logging
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from .riscv_executor import executor, execute_and_callback_async

logger = logging.getLogger(__name__)

@method_decorator(csrf_exempt, name='dispatch')
class ExecuteProgramView(APIView):
    """
    ЕДИНСТВЕННЫЙ эндпоинт сервиса
    
    PUT /api/execute/
    
    Принимает программу, выполняет асинхронно с задержкой 5-10 секунд,
    отправляет результат на callback URL.
    
    Входные данные:
    {
        "program_id": 123,
        "init_t1": 100,
        "init_t2": 200,
        "commands_with_operands": [
            {
                "com_name": "ADD Immediate",
                "rd_num": 1,
                "rs_num": 1,
                "operand": 50
            }
        ],
        "callback_url": "http://main-backend/api/programs/123/complete",
        "api_key": "simple-secret-key"  # опционально
    }
    
    Выходные данные (немедленный ответ):
    {
        "status": "accepted",
        "program_id": 123,
        "message": "Программа принята к выполнению"
    }
    """
    
    def put(self, request):
        try:
            # Простая валидация
            data = request.data
            
            if not data:
                return Response(
                    {"status": "error", "message": "Пустой запрос"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Обязательные поля
            required = ['program_id', 'init_t1', 'init_t2', 'commands_with_operands', 'callback_url']
            for field in required:
                if field not in data:
                    return Response(
                        {"status": "error", "message": f"Отсутствует поле: {field}"},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            
            # Проверяем типы
            try:
                program_id = int(data['program_id'])
                init_t1 = int(data['init_t1'])
                init_t2 = int(data['init_t2'])
                commands = data['commands_with_operands']
                callback_url = str(data['callback_url'])
                api_key = data.get('api_key')
                
                if not isinstance(commands, list):
                    return Response(
                        {"status": "error", "message": "commands_with_operands должен быть списком"},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                    
            except (ValueError, TypeError):
                return Response(
                    {"status": "error", "message": "Некорректные типы данных"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Минимальная проверка команд
            for i, cmd in enumerate(commands):
                if not isinstance(cmd, dict):
                    return Response(
                        {"status": "error", "message": f"Команда {i} должна быть объектом"},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                
                cmd_required = ['com_name', 'rd_num', 'rs_num', 'operand']
                for field in cmd_required:
                    if field not in cmd:
                        return Response(
                            {"status": "error", "message": f"Команда {i}: нет поля {field}"},
                            status=status.HTTP_400_BAD_REQUEST
                        )
                
                # Проверяем регистры
                if cmd['rd_num'] not in [1, 2] or cmd['rs_num'] not in [1, 2]:
                    return Response(
                        {"status": "error", "message": f"Команда {i}: регистры должны быть 1 или 2"},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            
            # Логируем принятие задачи
            logger.info(f"Принята программа {program_id}, callback: {callback_url}")
            
            # Запускаем асинхронное выполнение
            executor.submit(
                execute_and_callback_async,
                program_id,
                init_t1,
                init_t2,
                commands,
                callback_url,
                api_key
            )
            
            # Немедленный ответ
            return Response({
                "status": "accepted",
                "program_id": program_id,
                "message": "Программа принята к выполнению. Результат будет отправлен на указанный URL.",
                "estimated_time": "5-10 секунд",
                "callback_url": callback_url
            }, status=status.HTTP_202_ACCEPTED)
            
        except Exception as e:
            logger.error(f"Ошибка обработки запроса: {e}")
            return Response({
                "status": "error",
                "message": "Внутренняя ошибка сервиса"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)