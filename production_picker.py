"""Native local selection. Only the Studio process receives file paths."""
import gi,json
gi.require_version('Gtk','3.0')
from gi.repository import Gtk,Gdk,Gio

def main():
    window=Gtk.Window(title='Post Supervisor  /  Production intake')
    window.set_default_size(580,380)
    window.set_position(Gtk.WindowPosition.CENTER)
    window.set_keep_above(True)
    box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=14,margin=22)
    window.add(box)
    selected={}
    result=[]
    heading=Gtk.Label()
    heading.set_markup('<big><b>Drop files and folders here</b></big>')
    box.pack_start(heading,False,False,0)
    box.pack_start(Gtk.Label(label='Local files only  ·  Top level of each folder  ·  Originals stay in place'),False,False,0)
    scroll=Gtk.ScrolledWindow()
    listing=Gtk.Label(xalign=0,yalign=0)
    scroll.add(listing)
    box.pack_start(scroll,True,True,0)
    buttons=Gtk.Box(spacing=8)
    box.add(buttons)
    def button(title,callback):
        b=Gtk.Button(label=title)
        b.connect('clicked',callback)
        buttons.add(b)
        return b
    def refresh():
        listing.set_text('\n'.join(selected))
        review.set_sensitive(bool(selected))
        review.set_label('Review selection (%d)'%len(selected))
    def choose(folder):
        dialog=Gtk.FileChooserDialog(title='Select local inputs',transient_for=window,
              action=Gtk.FileChooserAction.SELECT_FOLDER if folder else Gtk.FileChooserAction.OPEN)
        dialog.add_buttons('Cancel',Gtk.ResponseType.CANCEL,'Add',Gtk.ResponseType.OK)
        dialog.set_select_multiple(True)
        dialog.set_local_only(True)
        if dialog.run()==Gtk.ResponseType.OK:
            selected.update(dict.fromkeys(dialog.get_filenames()))
        dialog.destroy()
        refresh()
    def drop(_,ctx,x,y,data,info,time):
        for uri in data.get_uris() or []:
            if uri.startswith('file:///'):
                p=Gio.File.new_for_uri(uri).get_path()
                if p:selected[p]=None
        Gtk.drag_finish(ctx,True,False,time)
        refresh()
    def confirm(_):
        result.extend(selected)
        window.destroy()
    window.drag_dest_set(Gtk.DestDefaults.ALL,[],Gdk.DragAction.COPY)
    window.drag_dest_add_uri_targets()
    window.connect('drag-data-received',drop)
    button('Add files',lambda _:choose(False))
    button('Add folders',lambda _:choose(True))
    button('Clear',lambda _:(selected.clear(),refresh()))
    button('Cancel',lambda _:window.destroy())
    review=button('Review selection',confirm)
    review.get_style_context().add_class('suggested-action')
    refresh()
    window.connect('destroy',Gtk.main_quit)
    window.show_all()
    Gtk.main()
    print(json.dumps(result))
if __name__=='__main__':main()
