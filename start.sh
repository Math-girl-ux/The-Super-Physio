#!/bin/bash
export FLASK_APP=pote.py
flask run --host=0.0.0.0 --port=$PORT
