"""
Brazilian Healthcare Patient Simulation
======================================

Generates patients for Brazilian healthcare exams with realistic distribution.
"""

import random
import time
import threading
from datetime import datetime
from typing import Dict, List
from queuecore import *


def create_brazilian_healthcare_setup():
    """Create Brazilian healthcare facility setup"""
    
    # Create staff
    staff = [
        Staff("ENF001", "Enfermeira Ana", StaffType.NURSE, 
              specialties=[ExamType.EXAMES_LABORATORIAIS, ExamType.ELETROCARDIOGRAMA]),
        Staff("ENF002", "Enfermeira Maria", StaffType.NURSE,
              specialties=[ExamType.ESPIROMETRIA, ExamType.TVI_ACUIDADE_VISUAL]),
        Staff("TEC001", "Técnico João", StaffType.TECHNICIAN,
              specialties=[ExamType.AUDIOMETRIA, ExamType.RX]),
        Staff("TEC002", "Técnica Paula", StaffType.TECHNICIAN,
              specialties=[ExamType.ELETROENCEFALOGRAMA, ExamType.TESTE_ERGOMETRICO]),
        Staff("MD001", "Dr. Silva", StaffType.MD,
              specialties=[ExamType.CONSULTA_OCUPACIONAL, ExamType.CONSULTA_OFTALMOLOGICA]),
        Staff("MD002", "Dra. Santos", StaffType.MD,
              specialties=[ExamType.CONSULTA_OCUPACIONAL, ExamType.CONSULTA_OFTALMOLOGICA])
    ]
    
    # Create exam rooms
    rooms = [
        ExamRoom("SALA01", [ExamType.EXAMES_LABORATORIAIS], assigned_staff=staff[0]),
        ExamRoom("SALA02", [ExamType.AUDIOMETRIA], assigned_staff=staff[2]),
        ExamRoom("SALA03", [ExamType.CONSULTA_OCUPACIONAL], assigned_staff=staff[4]),
        ExamRoom("SALA04", [ExamType.CONSULTA_OFTALMOLOGICA], assigned_staff=staff[5]),
        ExamRoom("SALA05", [ExamType.ELETROCARDIOGRAMA], assigned_staff=staff[0]),
        ExamRoom("SALA06", [ExamType.ELETROENCEFALOGRAMA], assigned_staff=staff[3]),
        ExamRoom("SALA07", [ExamType.ESPIROMETRIA], assigned_staff=staff[1]),
        ExamRoom("SALA08", [ExamType.RX], assigned_staff=staff[2]),
        ExamRoom("SALA09", [ExamType.TESTE_ERGOMETRICO], assigned_staff=staff[3]),
        ExamRoom("SALA10", [ExamType.TVI_ACUIDADE_VISUAL], assigned_staff=staff[1])
    ]
    
    return staff, rooms


class BrazilianPatientSimulator:
    """Patient simulator for Brazilian healthcare exams"""
    
    def __init__(self, queue_manager):
        self.queue_manager = queue_manager
        self.running = False
        self.simulator_thread = None
        self.patients_added = 0
        self.arrival_interval = 60.0  # 60 seconds (1 minutes) between arrivals
        
        # Balanced exam distribution to ensure all queues are populated
        self.exam_weights = {
            ExamType.CONSULTA_OCUPACIONAL: 0.15,
            ExamType.EXAMES_LABORATORIAIS: 0.14,
            ExamType.ELETROCARDIOGRAMA: 0.15,
            ExamType.TVI_ACUIDADE_VISUAL: 0.12,
            ExamType.AUDIOMETRIA: 0.10,
            ExamType.ESPIROMETRIA: 0.08,
            ExamType.RX: 0.05,
            ExamType.CONSULTA_OFTALMOLOGICA: 0.08,
            ExamType.TESTE_ERGOMETRICO: 0.07,
            ExamType.ELETROENCEFALOGRAMA: 0.06
        }
    
    def _generate_realistic_patient(self, force_priority: Optional[str] = None) -> Patient:
        """Generate patient with realistic Brazilian healthcare exam, with optional priority forcing."""
        # Select exam type based on realistic distribution
        exam_type = random.choices(
            list(self.exam_weights.keys()),
            weights=list(self.exam_weights.values())
        )[0]
        
        # Create patient
        patient = create_sample_patient(exam_type)
        
        # Set priority based on simulation phase
        if force_priority == 'high':
            patient.priority_level = random.choice([4, 5])
            patient.category = random.choice(["PCD", "Idoso", "Demissional"])
        elif force_priority == 'low':
            patient.priority_level = random.choice([1, 2])
        else:
            # Original realistic priority logic
            if exam_type in [ExamType.ELETROCARDIOGRAMA, ExamType.TESTE_ERGOMETRICO]:
                patient.priority_level = random.choice([2, 3])
            elif exam_type == ExamType.CONSULTA_OCUPACIONAL:
                patient.priority_level = random.choice([1, 2])
            else:
                patient.priority_level = 1
        
        # Simulate prerequisite completion
        for prereq in patient.prerequisites:
            if prereq.type != PrerequisiteType.NONE:
                prereq.completed = random.random() < 0.9
        
        return patient
    
    def add_single_patient(self):
        """Generates and adds a single patient to the queue."""
        patient = self._generate_realistic_patient()
        success = self.queue_manager.add_patient(patient)
        if success:
            print(f"👨‍⚕️ Manually added patient {patient.patient_id} for {patient.exam_name}.")
        else:
            print(f"⚠️ Failed to add manual patient.")
        return success

    def simulate_patient_burst(self, count=20):
        """Generates and adds a burst of new patients."""
        print(f"💥 Simulating a burst of {count} new patients...")
        for _ in range(count):
            self.add_single_patient()

    def start_simulation(self, duration_minutes: int = 30):
        """Start patient arrival simulation with detailed logging"""
        if self.running:
            return
        
        self.running = True
        self.patients_added = 0
        
        def simulation_worker():
            print(f"🏥 Iniciando simulação de pacientes por {duration_minutes} minutos...")
            start_time = datetime.now()
            
            while (datetime.now() - start_time).total_seconds() / 60 < duration_minutes and self.running:
                try:
                    # Determine simulation phase
                    elapsed_seconds = (datetime.now() - start_time).total_seconds()
                    
                    # Phase 1: Low priority patients for the first 30 seconds
                    if elapsed_seconds < 30:
                        patient = self._generate_realistic_patient(force_priority='low')
                    # Phase 2: High priority patients after 30 seconds
                    else:
                        patient = self._generate_realistic_patient(force_priority='high')

                    # Add to queue using smart distribution
                    success = self.queue_manager.add_patient(patient)
                    
                    if success:
                        self.patients_added += 1
                        prereq_status = "✅" if patient.has_completed_prerequisites() else "⚠️"
                        
                        # Detailed patient logging
                        arrival_time = patient.arrival_time.strftime("%H:%M:%S")
                        print(f"🆕 [{arrival_time}] Paciente {patient.patient_id} chegou")
                        print(f"   👤 Exame: {patient.exam_name}")
                        print(f"   ⏱️  Duração: {patient.estimated_duration}min | Prioridade: {patient.priority_level}")
                        print(f"   📋 Pré-requisitos: {prereq_status}")
                        
                        # Show which queue was selected
                        best_queue = self.queue_manager.distributor.find_best_queue_for_patient(patient)
                        if best_queue:
                            queue = self.queue_manager.exam_queues[best_queue]
                            wait_time = queue.get_estimated_wait_time()
                            position = len(queue.patients)
                            print(f"   🎯 Fila: {best_queue} | Posição: {position} | Espera estimada: {wait_time:.0f}min")
                            
                            # Patient persona analysis
                            if patient.priority_level > 3:
                                print(f"   🚨 ALTA PRIORIDADE - Paciente necessita atendimento urgente")
                            elif not patient.has_completed_prerequisites():
                                missing = [p.type.value for p in patient.get_missing_prerequisites()]
                                print(f"   ⚠️  PENDÊNCIAS: {', '.join(missing)}")
                    
                    time.sleep(self.arrival_interval)
                    
                except Exception as e:
                    print(f"❌ Erro na simulação: {e}")
                    time.sleep(5)
            
            print(f"✅ Simulação concluída. {self.patients_added} pacientes adicionados.")
        
        self.simulator_thread = threading.Thread(target=simulation_worker, daemon=True)
        self.simulator_thread.start()
    
    def run_simulation(self, duration_minutes: int = 30):
        """Run patient simulation only (no GUI)"""
        print("\n" + "="*70)
        print("🔬 SIMULAÇÃO DE PACIENTES - SAÚDE OCUPACIONAL")
        print("="*70)
        
        try:
            # Start patient simulation
            self.start_simulation(duration_minutes)
            print(f"👥 Simulação de pacientes iniciada ({duration_minutes} min)")
            
            # Wait for simulation to complete
            start_time = datetime.now()
            while self.running:
                elapsed = (datetime.now() - start_time).total_seconds() / 60
                if elapsed >= duration_minutes:
                    break
                time.sleep(5)
            
        except KeyboardInterrupt:
            print("\n⚠️  Simulação interrompida pelo usuário")
        finally:
            self.stop_simulation()
    
    def stop_simulation(self):
        """Stop the simulation"""
        self.running = False
        if self.simulator_thread:
            self.simulator_thread.join(timeout=5)
    
    def get_stats(self) -> Dict:
        """Get simulation statistics"""
        return {
            'patients_added': self.patients_added,
            'simulation_running': self.running,
            'arrival_interval': self.arrival_interval  # in seconds
        }