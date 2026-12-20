"""Fusion script. Imports one user-selected STEP file into a new document."""
def run(context):
    import adsk.core
    app=adsk.core.Application.get()
    ui=app.userInterface
    dlg=ui.createFileDialog()
    dlg.title='Glimmer | Open STEP in a new document'
    dlg.filter='STEP files (*.step;*.stp)'
    if dlg.showOpen()!=adsk.core.DialogResults.DialogOK:return
    try:
        manager=app.importManager
        options=manager.createSTEPImportOptions(dlg.filename)
        doc=manager.importToNewDocument(options)
        if not doc:raise RuntimeError('Import returned no document')
        app.activeViewport.fit()
    except Exception as exc:
        ui.messageBox('Import failed. '+str(exc))
