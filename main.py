#!/usr/bin/env python3
"""
Punto de entrada principal para Thesis Consensus.
Uso rápido:
    python main.py --project mi_proyecto --topic "How is IT Service Management (ITSM) or ITIL implemented in higher education institutions and university help desks?"
    python main.py --list-projects
    python main.py --interactive
"""

import sys
from thesis_consensus.cli import main

if __name__ == "__main__":
    main()
