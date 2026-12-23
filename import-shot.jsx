// After Effects · run from the extracted archive. No save, network or render.
(function () {
    var folder = File($.fileName).parent;
    var source = File.openDialog("Select the source for this operation");
    if (!source) return;
    var candidate = File.openDialog("Select its matching FX candidate");
    if (!candidate) return;
    app.beginUndoGroup("Portable shot review");
    try {
        var project = app.project || app.newProject();
        var bin = project.items.addFolder("Portable shot review");
        function load(file, sequence) {
            var opts = new ImportOptions(file);
            opts.sequence = sequence;
            var item = project.importFile(opts);
            item.parentFolder = bin;
            return item;
        }
        var a = load(source, false), b = load(candidate, false);
        if (a.width !== b.width || a.height !== b.height || Math.abs(a.frameRate-b.frameRate) > 0.001 ||
            Math.abs(a.duration-b.duration) > 0.5/a.frameRate) throw Error("Check source and candidate timing.");
        var comp = project.items.addComp(b.name+" review", b.width, b.height, b.pixelAspect, b.duration, b.frameRate);
        comp.parentFolder = bin;
        var base = comp.layers.add(a);
        base.name = "01 Original";
        var result = comp.layers.add(b);
        result.name = "02 Result | toggle for comparison";
        if (b.hasAudio) result.audioEnabled = false;
        var masks = Folder(folder.fsName+"/masks"); var files = masks.exists ? masks.getFiles("*.png") : [];
        if (files && files.length) {
            files.sort(function(a,b){ return a.name < b.name ? -1 : 1; });
            var matte = load(files[0], true);
            matte.mainSource.conformFrameRate = b.frameRate;
            var layer = comp.layers.add(matte);
            layer.name = "03 Mask | reference only";
            layer.startTime = parseInt(files[0].name,10) / b.frameRate;
            layer.enabled = false;
            layer.guideLayer = true;
        }
        comp.openInViewer();
    } catch (err) { alert("Check this shot. "+err.toString()); }
    finally { app.endUndoGroup(); }
})();
