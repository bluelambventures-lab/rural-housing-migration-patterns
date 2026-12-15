.PHONY: install data map all clean
install: ; pip install -r requirements.txt
data:    ; python -m etl.build_panel
map:     ; python -m viz.build_map
all:     ; python run_pipeline.py
clean:   ; rm -rf data/raw
