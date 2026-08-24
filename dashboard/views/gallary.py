from django.shortcuts import render, redirect, get_object_or_404

from gallery.models import Gallery

from dashboard.forms.gallery_form import GalleryForm


def gallery_list(request):

    gallery = Gallery.objects.all()

    return render(
        request,
        'dashboard/gallery/list.html',
        {
            'gallery': gallery
        }
    )


def gallery_add(request):

    form = GalleryForm(request.POST or None,
                       request.FILES or None)

    if form.is_valid():

        form.save()

        return redirect('gallery_list')

    return render(
        request,
        'dashboard/gallery/add.html',
        {
            'form': form
        }
    )


def gallery_edit(request, pk):

    image = get_object_or_404(Gallery, pk=pk)

    form = GalleryForm(
        request.POST or None,
        request.FILES or None,
        instance=image
    )

    if form.is_valid():

        form.save()

        return redirect('gallery_list')

    return render(
        request,
        'dashboard/gallery/edit.html',
        {
            'form': form
        }
    )


def gallery_delete(request, pk):

    image = get_object_or_404(Gallery, pk=pk)

    image.delete()

    return redirect('gallery_list')