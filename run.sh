#!/bin/bash
if [ -f .env ]; then
  export $(cat .env | sed 's/#.*//g' | xargs)
fi
uvicorn main:app --host localhost --port ${PORT:-80} --reload