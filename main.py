#!/usr/bin/env python3
"""
Sistema de Filas - Saúde Ocupacional Brasileira
==============================================

Main application integrating:
1. Human avatar representation for patients
2. Smart queue distribution (shortest wait time)
3. Brazilian healthcare exams with correct durations
"""

import sys
import time
import threading
from datetime import datetime

from queuecore import *
from queuecare_ui import BrazilianHealthcareQueueManager, BrazilianHealthcarePygameDisplay
from simulate import BrazilianPatientSimulator, create_brazilian_healthcare_setup


def setup_brazilian_healthcare_facility():
    """Setup complete Brazilian healthcare facility"""
    print("🏥 Configurando Sistema de Saúde Ocupacional...")
    
    # Create queue manager
    queue_manager = BrazilianHealthcareQueueManager()
    
    # Get staff and rooms
    staff, rooms = create_brazilian_healthcare_setup()
    
    # Add rooms to manager
    for room in rooms:
        queue_manager.add_exam_room(room)
    
    # Create exam queues (one per exam type for smart distribution)
    exam_queues = [
        ExamQueue("FILA_LAB", [ExamType.EXAMES_LABORATORIAIS]),
        ExamQueue("FILA_AUDIO", [ExamType.AUDIOMETRIA]),
        ExamQueue("FILA_OCUP", [ExamType.CONSULTA_OCUPACIONAL]),
        ExamQueue("FILA_OFTALMO", [ExamType.CONSULTA_OFTALMOLOGICA]),
        ExamQueue("FILA_ECG", [ExamType.ELETROCARDIOGRAMA]),
        ExamQueue("FILA_EEG", [ExamType.ELETROENCEFALOGRAMA]),
        ExamQueue("FILA_ESPIRO", [ExamType.ESPIROMETRIA]),
        ExamQueue("FILA_RX", [ExamType.RX]),
        ExamQueue("FILA_ERGO", [ExamType.TESTE_ERGOMETRICO]),
        ExamQueue("FILA_TVI", [ExamType.TVI_ACUIDADE_VISUAL])
    ]
    
    for queue in exam_queues:
        queue_manager.add_exam_queue(queue)
    
    print(f"✅ {len(rooms)} salas configuradas")
    print(f"✅ {len(exam_queues)} filas criadas")
    print(f"✅ {len(staff)} profissionais alocados")
    
    # Print setup details
    print("\n📋 Configuração das Salas:")
    for room in rooms:
        exam_name = EXAM_NAMES.get(room.exam_types[0], "Exame")
        duration = EXAM_DURATIONS.get(room.exam_types[0], 15)
        staff_name = room.assigned_staff.name if room.assigned_staff else "Sem profissional"
        print(f"   {room.room_id}: {exam_name} ({duration}seg) - {staff_name}")
    
    return queue_manager


class BrazilianHealthcareApplication:
    """Main Brazilian healthcare application"""
    
    def __init__(self):
        self.queue_manager = setup_brazilian_healthcare_facility()
        self.simulator = BrazilianPatientSimulator(self.queue_manager)
        self.queue_manager.simulator = self.simulator  # Set circular reference
        self.display = None
        
    def run(self, duration_minutes: int = 15):
        """Run complete demo with Brazilian healthcare system"""
        print("\n" + "="*70)
        print("🇧🇷 SISTEMA DE FILAS - SAÚDE OCUPACIONAL BRASILEIRA")
        print("="*70)
        print("Melhorias implementadas:")
        print("✅ 1. Avatares humanos para representar pacientes")
        print("✅ 2. Distribuição inteligente (menor tempo de espera)")
        print("✅ 3. Exames com durações corretas")
        print("="*70)
        
        try:
            # Start queue monitoring
            self.queue_manager.start_monitoring()
            print("🔄 Sistema de monitoramento iniciado")
            
            # Start pygame display
            self.display = BrazilianHealthcarePygameDisplay(self.queue_manager, self.simulator)
            print("🎮 Interface gráfica inicializada")
            
            # Status monitoring
            self._start_status_monitoring()
            
            print(f"\n🎯 Sistema rodando por {duration_minutes} minutos")
            print("📊 Observe a distribuição inteligente de pacientes!")
            print("👤 Avatares humanos representam os pacientes")
            print("⏱️  Tempos de exame  implementados")
            print("\n🎮 Pressione ESC ou feche a janela para sair")
            
            # Run display
            self.display.run()
            
        except KeyboardInterrupt:
            print("\n⚠️  Sistema interrompido pelo usuário")
        except Exception as e:
            print(f"❌ Erro no sistema: {e}")
        finally:
            self._cleanup()
    
    def _start_status_monitoring(self):
        """Start background status monitoring"""
        def monitor_status():
            start_time = datetime.now()
            last_report = start_time
            
            while self.display and self.display.running:
                current_time = datetime.now()
                
                if (current_time - last_report).total_seconds() >= 15:
                    elapsed = (current_time - start_time).total_seconds()
                    stats = self.simulator.get_stats()
                    
                    # Calculate queue statistics
                    total_waiting = sum(len(queue.patients) for queue in self.queue_manager.exam_queues.values())
                    active_patients = len(self.queue_manager.active_patients)
                    
                    print(f"\n[{elapsed:.0f}s] 📊 Status do Sistema:")
                    print(f"  👥 Pacientes Gerados: {stats['patients_added']}")
                    print(f"  ⏳ Aguardando: {total_waiting}")
                    print(f"  🏥 Em Atendimento: {active_patients}")
                    
                    # Room utilization
                    occupied = sum(1 for room in self.queue_manager.exam_rooms.values() if room.is_occupied)
                    total = len(self.queue_manager.exam_rooms)
                    utilization = (occupied / total) * 100 if total > 0 else 0
                    print(f"  🏢 Utilização Salas: {occupied}/{total} ({utilization:.1f}%)")
                    
                    # Queue distribution analysis
                    print("  📋 Distribuição por Fila:")
                    for queue_id, queue in self.queue_manager.exam_queues.items():
                        if queue.patients:
                            wait_time = queue.get_estimated_wait_time()
                            ready = sum(1 for p in queue.patients if p.has_completed_prerequisites())
                            exam_name = EXAM_NAMES.get(queue.exam_types[0], "Exame")[:15]
                            print(f"     {exam_name}: {len(queue.patients)} total, {ready} prontos, {wait_time:.0f}seg espera")
                    
                    last_report = current_time
                
                time.sleep(1)
        
        monitor_thread = threading.Thread(target=monitor_status, daemon=True)
        monitor_thread.start()
    
    def _cleanup(self):
        """Cleanup resources"""
        print("\n🧹 Finalizando sistema...")
        
        if self.simulator:
            self.simulator.stop_simulation()
            print("✅ Simulação parada")
        
        if self.queue_manager:
            self.queue_manager.stop_monitoring()
            print("✅ Monitoramento parado")
        
        if self.display:
            self.display.stop()
            print("✅ Interface fechada")
        
        # Final statistics
        self._print_final_statistics()
    

    
    def _print_final_statistics(self):
        """Print final system statistics"""
        if not self.simulator:
            return
            
        stats = self.simulator.get_stats()
        total_patients = len(self.queue_manager.patient_history)
        completed = len([p for p in self.queue_manager.patient_history 
                        if p.status == ServiceStatus.COMPLETED])
        
        print("\n" + "="*50)
        print("📊 ESTATÍSTICAS FINAIS")
        print("="*50)
        print(f"Pacientes Gerados: {stats['patients_added']}")
        print(f"Total Processados: {total_patients}")
        print(f"Atendimentos Concluídos: {completed}")
        
        if total_patients > 0:
            completion_rate = (completed / total_patients) * 100
            print(f"Taxa de Conclusão: {completion_rate:.1f}%")
        
        # Exam type distribution
        exam_counts = {}
        for patient in self.queue_manager.patient_history:
            exam_name = patient.exam_name
            exam_counts[exam_name] = exam_counts.get(exam_name, 0) + 1
        
        if exam_counts:
            print("\n📋 Distribuição por Tipo de Exame:")
            for exam_name, count in sorted(exam_counts.items(), key=lambda x: x[1], reverse=True):
                percentage = (count / total_patients) * 100
                print(f"  {exam_name}: {count} ({percentage:.1f}%)")
        
        # Queue efficiency analysis
        print("\n⚡ Análise de Eficiência:")
        total_wait_time = sum(queue.get_estimated_wait_time() 
                             for queue in self.queue_manager.exam_queues.values())
        avg_wait_time = total_wait_time / len(self.queue_manager.exam_queues) if self.queue_manager.exam_queues else 0
        print(f"Tempo Médio de Espera: {avg_wait_time:.1f} segundos")
        
        # Smart distribution effectiveness
        queue_loads = [len(queue.patients) for queue in self.queue_manager.exam_queues.values()]
        if queue_loads:
            load_variance = sum((load - sum(queue_loads)/len(queue_loads))**2 for load in queue_loads) / len(queue_loads)
            print(f"Balanceamento de Filas: {'Excelente' if load_variance < 2 else 'Bom' if load_variance < 5 else 'Regular'}")
        
        print("="*50)


def main():
    """Main entry point"""
    mode = "start"  # Default mode
    duration = None
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "sim":
            mode = "sim"
            duration = int(sys.argv[2]) if len(sys.argv) > 2 else 60
        elif sys.argv[1] == "guisim":
            mode = "guisim"
        else:
            mode = "start"
    
    print("🚀 Iniciando Sistema de Filas - Saúde Ocupacional Brasileira")
    
    app = BrazilianHealthcareApplication()
    
    if mode == "sim":
        # Queue management + background sim
        app.simulator.start_simulation(duration)
        app.run()
    elif mode == "guisim":
        # Queue management + GUI + simulation
        app.simulator.start_simulation(30)
        app.run()
    else:
        # Just queue management, wait for API
        print("📡 Aguardando pacientes via API...")
        app.run()


if __name__ == "__main__":
    main()