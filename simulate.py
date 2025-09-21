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
        self.arrival_interval = 4.0  # 4 seconds between arrivals
        
        # Realistic exam distribution for occupational health
        self.exam_weights = {
            ExamType.CONSULTA_OCUPACIONAL: 0.25,      # Most common
            ExamType.EXAMES_LABORATORIAIS: 0.20,      # Very common
            ExamType.ELETROCARDIOGRAMA: 0.15,         # Common
            ExamType.TVI_ACUIDADE_VISUAL: 0.12,       # Common
            ExamType.AUDIOMETRIA: 0.10,               # Regular
            ExamType.ESPIROMETRIA: 0.08,              # Regular
            ExamType.RX: 0.05,                        # Less common
            ExamType.CONSULTA_OFTALMOLOGICA: 0.03,    # Less common
            ExamType.TESTE_ERGOMETRICO: 0.015,        # Rare
            ExamType.ELETROENCEFALOGRAMA: 0.005       # Very rare
        }
    
    def _generate_realistic_patient(self) -> Patient:
        """Generate patient with realistic Brazilian healthcare exam"""
        # Select exam type based on realistic distribution
        exam_type = random.choices(
            list(self.exam_weights.keys()),
            weights=list(self.exam_weights.values())
        )[0]
        
        # Assign a random client category
        categories = list(ClientCategory)
        weights = [0.02, 0.05, 0.1, 0.4, 0.1, 0.1, 0.23] # PCD, IDOSO, DEMISSIONAL, PERIODICO, MUDANCA_FUNCAO, RETORNO_TRABALHO, ADMISSIONAL
        category = random.choices(categories, weights=weights, k=1)[0]

        # Create patient
        patient = create_sample_patient(exam_type, category)
        
        # Simulate prerequisite completion
        for prereq in patient.prerequisites:
            if prereq.type != PrerequisiteType.NONE:
                # 90% chance prerequisites are completed for Brazilian patients
                prereq.completed = random.random() < 0.9
        
        # Simulate random appointment times
        if random.random() < 0.2: # 20% of patients have appointments
            patient.appointment_time = datetime.now() + timedelta(minutes=random.randint(1, 5))

        # Simulate completed exams
        if random.random() < 0.3:
            patient.completed_exams.add(ExamType.AUDIOMETRIA)
        if random.random() < 0.3:
            patient.completed_exams.add(ExamType.TVI_ACUIDADE_VISUAL)

        return patient
    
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
                    # Generate patient
                    patient = self._generate_realistic_patient()
                    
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
            'arrival_interval': self.arrival_interval
        }